"""Compatibility-policy, package-metadata, and CI-workflow consistency checks.

The workflow parser is deliberately a constrained textual contract rather than
a general YAML parser (PyYAML is not a declared dependency). The accepted
workflow shape is:

* Jobs live under ``jobs:`` as two-space-indented keys.
* Each job's matrix entries are inline sequence values named ``os`` and
  ``python-version`` (for example ``os: [ubuntu-latest, macos-latest]``).
* ``continue-on-error`` appears only on non-blocking jobs and equals ``true``.

The tests fail with actionable messages if metadata, policy documentation, or
workflow declarations drift apart. Static checks never claim that GitHub
Actions has executed; live CI status remains unverified until hosted runs exist.
"""

from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import typer
from pydantic import BaseModel

from cliforge import (
    CLIForge,
    OutputContract,
    ResolvedFormat,
    discover_commands,
    render_command_output,
)
from cliforge.testing import StreamHarness

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
WORKFLOW = ROOT / ".github" / "workflows" / "compatibility.yml"
COMPATIBILITY = ROOT / "docs" / "COMPATIBILITY.md"
README = ROOT / "README.md"

TIER1_OS = ("ubuntu-latest", "macos-latest")
TIER1_PYTHONS = ("3.11", "3.12", "3.13")
EXPECTED_REQUIRES_PYTHON = ">=3.11"
EXPECTED_DEPENDENCIES = [
    "pydantic>=2.5.3,<3.0.0",
    "typer>=0.29.2,<1.0.0",
]
REQUIRED_COMMANDS = (
    "uv sync --locked --dev",
    "uv run ruff check src tests examples",
    "uv run ruff format --check src tests examples",
    "uv run mypy --strict src tests examples",
    "uv run pytest --cov=cliforge --cov-report=term-missing",
    "uv run python -m build",
    "uv run twine check dist/*",
)
EXPECTED_USES = {
    "actions/checkout@v7.0.1",
    "actions/setup-python@v7.1.0",
    "astral-sh/setup-uv@v10.4.2",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _load_pyproject() -> dict[str, Any]:
    return tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))


def _requirement_name(requirement: str) -> str:
    return re.split(r"[<>=!~\[\];\s]", requirement, maxsplit=1)[0].lower()


def _workflow_text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _job_blocks(text: str) -> dict[str, str]:
    marker = "\njobs:\n"
    _require(marker in text, "workflow must contain a top-level `jobs:` section")
    jobs_text = text.split(marker, 1)[1]
    matches = list(re.finditer(r"^  ([A-Za-z0-9_-]+):[ \t]*$", jobs_text, re.MULTILINE))
    jobs: dict[str, str] = {}
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(jobs_text)
        jobs[match.group(1)] = jobs_text[start:end]
    _require(bool(jobs), "workflow must declare at least one job under `jobs:`")
    return jobs


def _inline_list(job: str, key: str, job_name: str) -> list[str]:
    pattern = re.compile(
        rf"^[ \t]+{re.escape(key)}:[ \t]*\[([^\]]*)\][ \t]*$", re.MULTILINE
    )
    match = pattern.search(job)
    _require(
        match is not None,
        f"workflow job {job_name!r} must declare `{key}` as an inline YAML list "
        f"(the documented constrained matrix contract)",
    )
    assert match is not None
    raw_items = match.group(1).split(",")
    return [item.strip().strip('"').strip("'") for item in raw_items if item.strip()]


def _job_runs_on(job: str) -> str:
    match = re.search(r"^[ \t]+runs-on:[ \t]*([^\n]+)$", job, re.MULTILINE)
    _require(match is not None, "workflow job is missing `runs-on:`")
    assert match is not None
    return match.group(1).strip().strip('"').strip("'")


def _continue_on_error(job: str) -> bool:
    match = re.search(r"^[ \t]+continue-on-error:[ \t]*([^\n]+)$", job, re.MULTILINE)
    if match is None:
        return False
    return match.group(1).strip().lower() == "true"


def _doc_table_row(text: str, label: str) -> list[str]:
    prefix = f"| **{label}** |"
    for line in text.splitlines():
        if line.startswith(prefix):
            return [cell.strip() for cell in line.strip("|").split("|")]
    raise AssertionError(f"docs/COMPATIBILITY.md is missing table row {label!r}")


def _doc_baseline_policy(text: str, label: str) -> tuple[str, tuple[str, ...], str]:
    cells = _doc_table_row(text, label)
    _require(
        len(cells) >= 5,
        f"docs/COMPATIBILITY.md {label!r} row must have five cells",
    )
    platform_cell = cells[1]
    os_match = re.match(r"`([^`]+)`", platform_cell)
    _require(
        os_match is not None,
        f"docs/COMPATIBILITY.md {label!r} platform cell must start with a "
        "backticked runner name",
    )
    assert os_match is not None
    versions = tuple(re.findall(r"`([0-9]+\.[0-9]+)`", platform_cell))
    return os_match.group(1), versions, cells[2]


# ---------------------------------------------------------------------------
# 1-4. Package metadata agrees with the accepted compatibility policy
# ---------------------------------------------------------------------------


def test_requires_python_matches_accepted_policy() -> None:
    project = _load_pyproject()["project"]
    actual = project["requires-python"]
    _require(
        actual == EXPECTED_REQUIRES_PYTHON,
        f"pyproject.toml requires-python is {actual!r}; accepted policy is "
        f"{EXPECTED_REQUIRES_PYTHON!r} (ADR-0003 / CMP-001)",
    )


def test_runtime_dependency_bounds_match_adr0003_and_cmp001() -> None:
    project = _load_pyproject()["project"]
    dependencies = project["dependencies"]
    _require(
        dependencies == EXPECTED_DEPENDENCIES,
        f"pyproject.toml runtime dependencies are {dependencies!r}; expected "
        f"exactly {EXPECTED_DEPENDENCIES!r} (ADR-0003 / CMP-001)",
    )
    names = {_requirement_name(item) for item in dependencies}
    _require(
        names == {"pydantic", "typer"},
        f"unexpected runtime dependency names {sorted(names)!r}; expected "
        "pydantic and typer only",
    )


def test_no_standalone_click_runtime_dependency() -> None:
    project = _load_pyproject()["project"]
    names = {_requirement_name(item) for item in project["dependencies"]}
    _require(
        "click" not in names,
        "pyproject.toml declares standalone click runtime dependency, violating "
        "OD-03 (Typer vendors Click internally)",
    )
    _require(
        "click" not in project.get("optional-dependencies", {}),
        "pyproject.toml declares a click optional dependency, violating OD-03",
    )


# ---------------------------------------------------------------------------
# 5-8. Policy documentation, CI matrix, and evidence-state honesty
# ---------------------------------------------------------------------------


def test_documented_tier1_policy_agrees_with_ci_matrix() -> None:
    compatibility = COMPATIBILITY.read_text(encoding="utf-8")
    documented_os: list[str] = []
    for label in ("Baseline Linux", "Baseline macOS"):
        os_name, versions, classification = _doc_baseline_policy(compatibility, label)
        documented_os.append(os_name)
        _require(
            versions == TIER1_PYTHONS,
            f"docs/COMPATIBILITY.md {label!r} documents Python {versions!r}; "
            f"expected Tier-1 versions {TIER1_PYTHONS!r}",
        )
        _require(
            "Tier-1 Blocking Target" in classification,
            f"docs/COMPATIBILITY.md {label!r} must classify {os_name!r} as a "
            "Tier-1 Blocking Target",
        )
    _require(
        tuple(documented_os) == TIER1_OS,
        f"docs/COMPATIBILITY.md Tier-1 platforms are {documented_os!r}; "
        f"expected {list(TIER1_OS)!r}",
    )

    jobs = _job_blocks(_workflow_text())
    _require("tier1" in jobs, "workflow must declare the `tier1` job")
    tier1 = jobs["tier1"]
    workflow_os = _inline_list(tier1, "os", "tier1")
    workflow_pythons = _inline_list(tier1, "python-version", "tier1")
    _require(
        tuple(workflow_os) == TIER1_OS,
        f"workflow tier1 matrix os is {workflow_os!r}; documented policy is "
        f"{list(TIER1_OS)!r}",
    )
    _require(
        tuple(workflow_pythons) == TIER1_PYTHONS,
        f"workflow tier1 matrix python-version is {workflow_pythons!r}; "
        f"documented policy is {list(TIER1_PYTHONS)!r}",
    )
    cells = {
        (os_name, python_version)
        for os_name in workflow_os
        for python_version in workflow_pythons
    }
    expected_cells = {
        (os_name, python_version)
        for os_name in TIER1_OS
        for python_version in TIER1_PYTHONS
    }
    _require(
        cells == expected_cells and len(cells) == 6,
        f"workflow tier1 matrix covers {sorted(cells)!r}; expected exactly the "
        f"six Tier-1 cells {sorted(expected_cells)!r}",
    )
    _require(
        all("windows" not in os_name for os_name in workflow_os),
        "windows-latest must not be part of the blocking Tier-1 matrix under OD-01",
    )


def test_workflow_includes_required_commands_and_minimal_permissions() -> None:
    text = _workflow_text()
    jobs = _job_blocks(text)
    _require("tier1" in jobs, "workflow must declare the `tier1` job")
    for job_name, job in jobs.items():
        for command in REQUIRED_COMMANDS:
            _require(
                command in job,
                f"workflow job {job_name!r} is missing required command {command!r}",
            )
        _require(
            re.search(r"^[ \t]+fail-fast:[ \t]*false[ \t]*$", job, re.MULTILINE)
            is not None,
            f"workflow job {job_name!r} must set fail-fast: false",
        )

    _require(
        "Verify installed wheel in an isolated environment" in jobs["tier1"]
        and "site-packages" in jobs["tier1"],
        "Tier-1 job must verify the installed wheel from site-packages in an "
        "isolated temporary environment",
    )
    sync_lines = [line.strip() for line in text.splitlines() if "uv sync" in line]
    _require(
        bool(sync_lines)
        and all(line == "run: uv sync --locked --dev" for line in sync_lines),
        f"every uv sync invocation must be the locked `uv sync --locked --dev`; "
        f"found {sync_lines!r}",
    )

    _require(
        re.search(
            r"^permissions:[ \t]*\n[ \t]+contents:[ \t]*read[ \t]*$",
            text,
            re.MULTILINE,
        )
        is not None,
        "workflow must declare top-level `permissions:` with `contents: read`",
    )
    _require(
        re.search(r"^[ \t]+[A-Za-z_-]+:[ \t]*write[ \t]*$", text, re.MULTILINE) is None,
        "workflow must not request write permissions",
    )
    _require(
        not any(
            token in text.lower()
            for token in (
                "pypi",
                "twine upload",
                "upload-artifact",
                "gh release",
                "secrets.",
            )
        ),
        "workflow must contain no publication, upload, release, or secrets usage",
    )


def test_workflow_trigger_configuration_and_action_pinning() -> None:
    text = _workflow_text()
    _require(
        "\non:\n" in text and "\npermissions:\n" in text,
        "workflow must declare top-level `on:` before `permissions:`",
    )
    on_block = text.split("\non:\n", 1)[1].split("\npermissions:\n", 1)[0]
    for trigger in ("push:", "pull_request:", "workflow_dispatch:"):
        _require(
            trigger in on_block,
            f"workflow trigger block is missing {trigger!r}",
        )
    _require(
        "branches: [main]" in on_block,
        "workflow push trigger must target the main branch",
    )

    uses = re.findall(r"^[ \t]*uses:[ \t]*([^\s#]+)[ \t]*$", text, re.MULTILINE)
    _require(
        set(uses) == EXPECTED_USES,
        f"workflow action references are {sorted(set(uses))!r}; expected only "
        f"verified official releases {sorted(EXPECTED_USES)!r}",
    )
    for action in uses:
        _require(
            re.search(r"@v\d+\.\d+\.\d+$", action) is not None,
            f"action reference {action!r} must be pinned to an exact verified "
            "release tag",
        )
    _require(
        text.count("python-version: ${{ matrix.python-version }}")
        == len(_job_blocks(text)),
        "each workflow job must configure actions/setup-python with the matrix "
        "python-version",
    )


def test_non_tier1_jobs_are_explicitly_non_blocking() -> None:
    jobs = _job_blocks(_workflow_text())
    _require(
        not _continue_on_error(jobs["tier1"]),
        "the required Tier-1 job must not use continue-on-error",
    )
    _require(
        "tier2-windows" in jobs,
        "workflow must declare the Tier-2 Windows best-effort job",
    )
    tier2 = jobs["tier2-windows"]
    _require(
        _continue_on_error(tier2),
        "Tier-2 Windows job must be non-blocking (continue-on-error: true)",
    )
    _require(
        _job_runs_on(tier2) == "windows-latest",
        "Tier-2 Windows job must run on windows-latest",
    )
    _require(
        tuple(_inline_list(tier2, "python-version", "tier2-windows")) == TIER1_PYTHONS,
        "Tier-2 Windows job must cover Python 3.11-3.13 without promoting it to Tier 1",
    )
    _require(
        "forward-compat-314" in jobs,
        "workflow must declare the non-blocking Python 3.14 forward-compat job",
    )
    forward = jobs["forward-compat-314"]
    _require(
        _continue_on_error(forward),
        "Python 3.14 forward-compat job must use continue-on-error: true",
    )
    _require(
        tuple(_inline_list(forward, "python-version", "forward-compat-314"))
        == ("3.14",),
        "forward-compat job must target Python 3.14",
    )


def test_policy_documents_tier2_forward_compat_and_unverified_status() -> None:
    text = COMPATIBILITY.read_text(encoding="utf-8")
    _require(
        "no platform or interpreter version is claimed as tested or verified" in text,
        "docs/COMPATIBILITY.md must not claim untested combinations are verified",
    )
    _require(
        "transition from `[UNVERIFIED]` to `[REPO-VERIFIED]` **only after**" in text,
        "docs/COMPATIBILITY.md must require green hosted CI before labeling cells "
        "as [REPO-VERIFIED]",
    )

    baseline_labels = ("Baseline Linux", "Baseline macOS", "Windows Compatibility")
    for label in baseline_labels:
        cells = _doc_table_row(text, label)
        status_cell = cells[-1]
        _require(
            "[UNVERIFIED]" in status_cell and "[REPO-VERIFIED]" not in status_cell,
            f"docs/COMPATIBILITY.md {label!r} status must remain [UNVERIFIED] "
            f"until hosted CI runs; found {status_cell!r}",
        )

    windows_row = " | ".join(_doc_table_row(text, "Windows Compatibility"))
    _require(
        "Tier-2 Best-Effort" in windows_row
        and "not a blocking Tier-1 matrix cell" in windows_row,
        "docs/COMPATIBILITY.md must classify Windows as Tier-2 best-effort, not Tier 1",
    )
    forward_cells = _doc_table_row(text, "Forward-Compatibility Targets")
    forward_row = " | ".join(forward_cells)
    _require(
        "3.14" in forward_row and "3.15" in forward_row,
        "docs/COMPATIBILITY.md must track Python 3.14 and 3.15 as forward-compatible",
    )
    _require(
        "continue-on-error: true" in forward_row,
        "docs/COMPATIBILITY.md must mark Python 3.14 CI as continue-on-error: true",
    )
    _require(
        "[UNVERIFIED]" in forward_cells[-1],
        "docs/COMPATIBILITY.md forward-compatibility targets must remain [UNVERIFIED]",
    )


# ---------------------------------------------------------------------------
# 9. LF-independent canonical output and policy/README honesty
# ---------------------------------------------------------------------------


class _LfPayload(BaseModel):
    task: str
    priority: str


def _serialize_outputs(
    linesep: str, monkeypatch: pytest.MonkeyPatch
) -> tuple[bytes, bytes, bytes]:
    monkeypatch.setattr(os, "linesep", linesep)
    contract = OutputContract(output_model=_LfPayload)
    payload = _LfPayload(task="lf", priority="normal")

    json_harness = StreamHarness()
    render_command_output(
        payload,
        output_contract=contract,
        command="plan",
        output_format=ResolvedFormat.JSON,
        streams=json_harness.streams,
    )

    human_harness = StreamHarness()
    render_command_output(
        payload,
        output_contract=contract,
        command="plan",
        output_format=ResolvedFormat.HUMAN,
        streams=human_harness.streams,
    )

    app = typer.Typer(name="lf-probe", rich_markup_mode=None)
    forge = CLIForge(app, version="0.1.0")

    @forge.command(output_model=_LfPayload)
    def plan(task: str) -> _LfPayload:
        return _LfPayload(task=task, priority="normal")

    discovery = discover_commands(app).to_json().encode("utf-8")
    return json_harness.stdout_bytes, human_harness.stdout_bytes, discovery


def test_protocol_outputs_are_lf_only_regardless_of_os_linesep(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    native = _serialize_outputs(os.linesep, monkeypatch)
    crlf = _serialize_outputs("\r\n", monkeypatch)
    lf = _serialize_outputs("\n", monkeypatch)
    _require(
        native == crlf == lf,
        "protocol output bytes changed with os.linesep; JSON/human/discovery "
        "output must always use LF regardless of host line endings",
    )
    for label, payload in zip(
        ("result JSON", "human result", "discovery JSON"), native, strict=True
    ):
        _require(
            payload.endswith(b"\n") and b"\r" not in payload,
            f"{label} output must end with a single LF and contain no CR bytes",
        )


def test_readme_distinguishes_supported_ranges_from_verified_combinations() -> None:
    text = README.read_text(encoding="utf-8")
    _require(
        "not published on PyPI" in text,
        "README must state that CLIForge is not published on PyPI",
    )
    _require(
        "pip install cliforge" not in text.lower(),
        "README must not present public PyPI installation as available",
    )
    _require(
        'requires-python = ">=3.11"' in text,
        "README must document the requires-python range accurately",
    )
    _require(
        "pydantic>=2.5.3,<3.0.0" in text and "typer>=0.29.2,<1.0.0" in text,
        "README must document the accepted Pydantic and Typer bounds",
    )
    _require(
        "Tier 1" in text and "Tier 2" in text and "3.14" in text,
        "README must document the OD-01 Tier-1/Tier-2 policy and Python 3.14 target",
    )
    _require(
        "Hosted CI results are pending" in text or "no hosted CI run" in text,
        "README must not claim hosted CI compatibility results that do not exist yet",
    )
