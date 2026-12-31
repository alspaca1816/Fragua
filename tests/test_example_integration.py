"""Integration, subprocess, discovery, and README checks for the reference example."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import cast

import pytest
import typer
from typer.testing import CliRunner

from cliforge.testing import (
    StreamHarness,
    assert_clean_error_streams,
    assert_discovery_document,
    assert_json_error,
    assert_json_result,
    assert_no_raw_ansi,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "task_runner_cli.py"
README = ROOT / "README.md"

REQUIRED_README_HEADINGS = (
    "## CLIForge",
    "## Version",
    "## Requirements",
    "## Installation",
    "## Quickstart",
    "## Integrating an Existing Typer Application",
    "## Legacy Human-Only Commands",
    "## Structured Commands and Pydantic Output Contracts",
    "## JSON Output and Structured Errors",
    "## Confirmation Semantics and `--yes`",
    "## Non-Executing Command Discovery",
    "## Global Options and Supported Positions",
    "## Reference Example Invocations",
    "## Testing and Development",
    "## Compatibility Policy (Tier 1 and Tier 2)",
)


def _controlled_env() -> dict[str, str]:
    """Return a deterministic subprocess environment without source leakage."""
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["PYTHONUTF8"] = "1"
    env["NO_COLOR"] = "1"
    env["TERM"] = "dumb"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run_example(*args: str, cwd: Path) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-B", str(EXAMPLE), *args],
        cwd=cwd,
        env=_controlled_env(),
        input=b"",
        capture_output=True,
        check=False,
        timeout=60,
    )


def _harness_from(stdout: bytes, stderr: bytes) -> StreamHarness:
    harness = StreamHarness()
    harness.streams.stdout.write(stdout.decode("utf-8"))
    harness.streams.stderr.write(stderr.decode("utf-8"))
    return harness


def _canonical_bytes(value: object) -> bytes:
    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


@pytest.fixture()
def example_module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    module_name = "cliforge_reference_task_runner_example"
    spec = importlib.util.spec_from_file_location(module_name, EXAMPLE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, module_name, module)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# A. Legacy compatibility
# ---------------------------------------------------------------------------


def test_legacy_human_only_command_and_typer_help(tmp_path: Path) -> None:
    legacy = _run_example("status", "alpha", cwd=tmp_path)
    assert legacy.returncode == 0, legacy.stderr
    assert legacy.stderr == b""
    assert legacy.stdout == b"Service alpha: ready (simulated)\n"

    rejected = _run_example("status", "alpha", "--output", "json", cwd=tmp_path)
    assert rejected.returncode == 6, rejected.stderr
    assert rejected.stdout == b""
    assert b"Traceback" not in rejected.stderr
    assert_json_error(
        rejected.stderr,
        code="UNSUPPORTED_OUTPUT_FORMAT",
        exit_code=6,
        command="status",
    )

    help_result = _run_example("--help", cwd=tmp_path)
    assert help_result.returncode == 0, help_result.stderr
    assert help_result.stderr == b""
    help_text = help_result.stdout.decode("utf-8")
    for token in (
        "status",
        "plan",
        "run",
        "fail",
        "--output",
        "--yes",
        "--cliforge-discover",
    ):
        assert token in help_text

    plan_help = _run_example("plan", "--help", cwd=tmp_path)
    assert plan_help.returncode == 0, plan_help.stderr
    plan_help_text = plan_help.stdout.decode("utf-8")
    for token in ("task", "--priority", "--output", "--yes", "--cliforge-discover"):
        assert token in plan_help_text

    missing_argument = _run_example("status", cwd=tmp_path)
    assert missing_argument.returncode == 2
    assert missing_argument.stdout == b""
    error = assert_json_error(missing_argument.stderr, exit_code=2, command="status")
    assert error["error"]["code"] in {"USAGE_ERROR", "VALIDATION_ERROR"}


# ---------------------------------------------------------------------------
# B. Structured success
# ---------------------------------------------------------------------------


def test_structured_success_canonical_output_and_global_positions(
    tmp_path: Path,
) -> None:
    leaf = _run_example(
        "plan",
        "write docs",
        "--priority",
        "high",
        "--output",
        "json",
        cwd=tmp_path,
    )
    assert leaf.returncode == 0, leaf.stderr
    assert leaf.stderr == b""
    assert leaf.stdout.endswith(b"\n") and b"\r" not in leaf.stdout
    assert_no_raw_ansi(leaf.stdout)
    document = assert_json_result(leaf.stdout, command="plan")
    assert document["data"] == {
        "priority": "high",
        "status": "planned",
        "task": "write docs",
    }
    assert leaf.stdout == _canonical_bytes(document)

    root = _run_example(
        "--output",
        "json",
        "plan",
        "write docs",
        "--priority",
        "high",
        cwd=tmp_path,
    )
    assert root.returncode == 0, root.stderr
    assert root.stderr == b""
    assert root.stdout == leaf.stdout

    leaf_overrides_root = _run_example(
        "--output",
        "human",
        "plan",
        "write docs",
        "--priority",
        "high",
        "--output",
        "json",
        cwd=tmp_path,
    )
    assert leaf_overrides_root.returncode == 0, leaf_overrides_root.stderr
    assert leaf_overrides_root.stderr == b""
    assert leaf_overrides_root.stdout == leaf.stdout

    human = _run_example(
        "--output", "human", "plan", "write docs", "--priority", "high", cwd=tmp_path
    )
    assert human.returncode == 0, human.stderr
    assert human.stderr == b""
    assert human.stdout == b"priority: high\nstatus: planned\ntask: write docs\n"


# ---------------------------------------------------------------------------
# C. Structured errors
# ---------------------------------------------------------------------------


def test_structured_error_stays_on_stderr_without_traceback(tmp_path: Path) -> None:
    result = _run_example("fail", "demo", "--output", "json", cwd=tmp_path)
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"Traceback" not in result.stdout
    assert b"Traceback" not in result.stderr
    assert result.stderr.endswith(b"\n") and b"\r" not in result.stderr
    assert_no_raw_ansi(result.stderr)
    document = assert_json_error(
        result.stderr, code="COMMAND_ERROR", exit_code=1, command="fail"
    )
    error = document["error"]
    assert error["category"] == "execution"
    assert error["message"] == "Simulated failure for task 'demo'."
    assert error["details"] == {"simulated": True, "task": "demo"}
    assert result.stderr == _canonical_bytes(document)

    auto = _run_example("fail", "demo", cwd=tmp_path)
    assert auto.returncode == 1
    assert auto.stdout == b""
    assert auto.stderr == result.stderr


# ---------------------------------------------------------------------------
# D. Confirmation
# ---------------------------------------------------------------------------


def test_confirmation_rejection_approval_and_no_side_effects(tmp_path: Path) -> None:
    before = set(tmp_path.iterdir())
    rejected = _run_example("run", "demo", cwd=tmp_path)
    assert rejected.returncode == 4
    assert rejected.stdout == b""
    assert b"Traceback" not in rejected.stderr
    envelope = assert_clean_error_streams(
        _harness_from(rejected.stdout, rejected.stderr)
    )
    assert envelope["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert envelope["error"]["exit_code"] == 4
    assert envelope["error"]["command"] == "run"
    assert envelope["error"]["details"] == {"operation": "run", "requires_yes": True}

    approved = _run_example("run", "demo", "--yes", "--output", "json", cwd=tmp_path)
    assert approved.returncode == 0, approved.stderr
    assert approved.stderr == b""
    document = assert_json_result(approved.stdout, command="run")
    assert document["data"] == {
        "simulated": True,
        "status": "simulated-complete",
        "task": "demo",
    }

    root_yes = _run_example("--yes", "run", "demo", "--output", "json", cwd=tmp_path)
    assert root_yes.returncode == 0, root_yes.stderr
    assert root_yes.stderr == b""
    assert root_yes.stdout == approved.stdout
    assert set(tmp_path.iterdir()) == before


def test_confirmation_gate_executes_callback_spy_only_after_approval(
    example_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    original = example_module.simulate_task

    def spy(task: str) -> object:
        calls.append(task)
        return original(task)

    monkeypatch.setattr(example_module, "simulate_task", spy)
    app = cast(typer.Typer, example_module.app)

    rejected = CliRunner().invoke(app, ["run", "demo"])
    assert rejected.exit_code == 4
    assert rejected.stdout == ""
    assert calls == []

    approved = CliRunner().invoke(app, ["--yes", "run", "demo", "--output", "json"])
    assert approved.exit_code == 0, approved.stderr
    assert approved.stderr == ""
    assert calls == ["demo"]
    document = assert_json_result(approved.stdout, command="run")
    assert document["data"]["task"] == "demo"


# ---------------------------------------------------------------------------
# E. Discovery
# ---------------------------------------------------------------------------


def test_discovery_document_root_leaf_and_output_positions(tmp_path: Path) -> None:
    root = _run_example("--cliforge-discover", cwd=tmp_path)
    assert root.returncode == 0, root.stderr
    assert root.stderr == b""
    assert root.stdout.endswith(b"\n") and b"\r" not in root.stdout
    assert_no_raw_ansi(root.stdout)
    document = assert_discovery_document(root.stdout, application_name="task-runner")
    assert document["application"] == {
        "name": "task-runner",
        "version": "0.1.0",
        "description": (
            "Harmless task-runner demonstration for the CLIForge integration API."
        ),
    }
    assert [command["path"] for command in document["commands"]] == [
        "fail",
        "plan",
        "run",
        "status",
    ]
    by_path = {command["path"]: command for command in document["commands"]}
    assert by_path["status"]["supports_json"] is False
    assert by_path["status"]["output_contract"] is None
    assert by_path["plan"]["supports_json"] is True
    assert by_path["plan"]["output_contract"]["model_name"] == "TaskPlan"
    assert by_path["plan"]["requires_confirmation"] is False
    assert by_path["run"]["requires_confirmation"] is True
    assert by_path["run"]["confirmation_prompt"] == "Run simulated task?"
    assert by_path["run"]["output_contract"]["model_name"] == "TaskRun"
    assert by_path["fail"]["supports_json"] is True

    plan_parameters = {
        parameter["name"]: parameter for parameter in by_path["plan"]["parameters"]
    }
    assert set(plan_parameters) == {"task", "priority"}
    assert plan_parameters["task"]["required"] is True
    assert plan_parameters["task"]["kind"] == "argument"
    assert plan_parameters["priority"]["default"] == "normal"
    assert plan_parameters["priority"]["opts"] == ["--priority"]
    assert [option["name"] for option in document["global_options"]] == [
        "output",
        "yes",
        "cliforge_discover",
    ]

    leaf = _run_example("plan", "--cliforge-discover", cwd=tmp_path)
    assert leaf.returncode == 0, leaf.stderr
    assert leaf.stderr == b""
    assert leaf.stdout == root.stdout

    human_override = _run_example(
        "--output", "human", "--cliforge-discover", cwd=tmp_path
    )
    assert human_override.returncode == 0, human_override.stderr
    assert human_override.stderr == b""
    assert human_override.stdout == root.stdout


def test_discovery_does_not_execute_registered_callbacks(
    example_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def forbidden(*args: object, **kwargs: object) -> object:
        calls.append("callback")
        raise AssertionError("command callback executed during discovery")

    for name in (
        "format_legacy_status",
        "build_task_plan",
        "simulate_task",
        "raise_demo_error",
    ):
        monkeypatch.setattr(example_module, name, forbidden)

    app = cast(typer.Typer, example_module.app)
    result = CliRunner().invoke(app, ["--cliforge-discover"])
    assert result.exit_code == 0, result.stderr
    assert result.stderr == ""
    assert calls == []
    assert_discovery_document(result.stdout, application_name="task-runner")


# ---------------------------------------------------------------------------
# F/G. Real subprocess behavior and location-independent execution
# ---------------------------------------------------------------------------


def test_example_runs_from_outside_repository_without_pythonpath(
    tmp_path: Path,
) -> None:
    copied = tmp_path / "task_runner_cli.py"
    copied.write_bytes(EXAMPLE.read_bytes())
    env = _controlled_env()
    assert "PYTHONPATH" not in env
    result = subprocess.run(
        [sys.executable, "-B", str(copied), "plan", "copied", "--output", "json"],
        cwd=tmp_path,
        env=env,
        input=b"",
        capture_output=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    document = assert_json_result(result.stdout, command="plan")
    assert document["data"] == {
        "priority": "normal",
        "status": "planned",
        "task": "copied",
    }


# ---------------------------------------------------------------------------
# README documentation consistency
# ---------------------------------------------------------------------------


def test_readme_required_sections_and_installation_accuracy() -> None:
    text = README.read_text(encoding="utf-8")
    for heading in REQUIRED_README_HEADINGS:
        assert heading in text, f"README is missing required section: {heading}"
    assert "0.1.0" in text
    assert "not yet implemented" not in text.lower()
    assert "pip install cliforge" not in text.lower()
    assert "not published on PyPI" in text
    assert 'requires-python = ">=3.11"' in text
    assert "pydantic>=2.5.3,<3.0.0" in text
    assert "typer>=0.29.2,<1.0.0" in text
    assert "examples/task_runner_cli.py" in text
    assert "Tier 1" in text and "Tier 2" in text
    assert "3.14" in text
    assert "requires separate Owner authorization" in text
