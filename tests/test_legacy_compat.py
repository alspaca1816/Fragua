"""TC-006 legacy command compatibility, stream preservation, and host exit tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import typer
from pydantic import BaseModel
from typer.testing import CliRunner

from cliforge import CLIForge, ConfirmationSpec, ExecutionConfig, OutputMode
from cliforge.core import ResolvedFormat, StreamSet
from cliforge.errors import (
    UnsupportedOutputError,
    emit_error,
    map_exception_to_envelope,
)

ROOT = Path(__file__).resolve().parents[1]
RUNNER = CliRunner()


class DeployResult(BaseModel):
    service: str
    replicas: int
    status: str


def _group_app() -> tuple[typer.Typer, CLIForge]:
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app)

    @app.callback()
    def root() -> None:
        return None

    return app, forge


def _error(result: Any) -> dict[str, Any]:
    payload: dict[str, Any] = json.loads(
        result.stderr[result.stderr.find('{"error":') :]
    )
    return payload


@pytest.mark.parametrize(
    "args", [["status", "api"], ["--output", "human", "status", "api"]]
)
def test_lc_legacy_auto_and_human_execute_identically(args: list[str]) -> None:
    app, _ = _group_app()

    @app.command()
    def status(service: str) -> None:
        typer.echo(f"Service {service}: healthy")

    result = RUNNER.invoke(app, args)
    assert result.exit_code == 0
    assert result.stdout == "Service api: healthy\n"
    assert result.stderr == ""


@pytest.mark.parametrize(
    "args",
    [["status", "api", "--output", "json"], ["--output", "json", "status", "api"]],
)
def test_lc_legacy_explicit_json_matches_fixture_2b(args: list[str]) -> None:
    app, _ = _group_app()
    calls: list[str] = []

    @app.command()
    def status(service: str) -> None:
        calls.append(service)
        typer.echo(f"Service {service}: healthy")

    result = RUNNER.invoke(app, args)
    assert result.exit_code == 6
    assert result.stdout == ""
    assert calls == []
    assert (
        result.stderr.encode("utf-8")
        == (
            ROOT / "tests" / "fixtures" / "error_unsupported_output.golden.json"
        ).read_bytes()
    )


def test_lc_partial_stdout_preserved_on_runtime_failure() -> None:
    app, _ = _group_app()

    @app.command()
    def risky() -> None:
        typer.echo("partial\n")
        raise RuntimeError("secret traceback text")

    result = RUNNER.invoke(app, ["risky"])
    assert result.exit_code == 10
    assert result.stdout == "partial\n\n"
    payload = _error(result)
    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert "secret traceback text" not in result.stderr


@pytest.mark.parametrize(
    ("code", "expected", "details"),
    [
        (42, 42, {"host_exit_code": 42}),
        (4, 1, {"host_exit_code": 4, "remapped_from_reserved": True}),
        (0, 0, None),
    ],
)
def test_lc_partial_stdout_and_host_exit_mapping(
    code: int, expected: int, details: dict[str, Any] | None
) -> None:
    app, _ = _group_app()

    @app.command()
    def risky() -> None:
        typer.echo("partial\n")
        raise typer.Exit(code)

    result = RUNNER.invoke(app, ["risky"])
    assert result.exit_code == expected
    assert result.stdout == "partial\n\n"
    if details is None:
        assert result.stderr == ""
    else:
        payload = _error(result)
        assert payload["error"]["exit_code"] == expected
        assert payload["error"]["details"] == details


def test_lc_coexistence_help_and_no_option_leak() -> None:
    app, forge = _group_app()
    seen: dict[str, Any] = {}

    @app.command()
    def status(ctx: typer.Context, service: str) -> None:
        seen.update(ctx.params)
        typer.echo(f"status:{service}")

    @forge.command(output_model=DeployResult)
    def deploy(ctx: typer.Context, service: str, replicas: int = 2) -> DeployResult:
        seen.update(ctx.params)
        return DeployResult(service=service, replicas=replicas, status="deployed")

    legacy = RUNNER.invoke(app, ["--yes", "--output", "human", "status", "api"])
    assert legacy.exit_code == 0 and legacy.stdout == "status:api\n"
    assert "output" not in seen and "yes" not in seen
    assert (
        _error(RUNNER.invoke(app, ["status", "api", "--output", "json"]))["error"][
            "code"
        ]
        == "UNSUPPORTED_OUTPUT_FORMAT"
    )

    upgraded = RUNNER.invoke(app, ["--yes", "deploy", "api", "--output", "json"])
    assert upgraded.exit_code == 0
    assert json.loads(upgraded.stdout)["kind"] == "result"
    assert "output" not in seen and "yes" not in seen
    assert RUNNER.invoke(app, ["--help"]).exit_code == 0
    assert RUNNER.invoke(app, ["deploy", "--help"]).exit_code == 0


def test_lc_legacy_confirmation_and_yes_noop() -> None:
    app, forge = _group_app()
    calls: list[str] = []

    @forge.command(confirmation=ConfirmationSpec(prompt="Run risky op?"))
    def risky() -> None:
        calls.append("risky")
        typer.echo("done")

    assert RUNNER.invoke(app, ["risky"]).exit_code == 4
    assert calls == []
    ok = RUNNER.invoke(app, ["--yes", "risky"])
    assert ok.exit_code == 0 and ok.stdout == "done\n"
    assert calls == ["risky"]


def test_lc_human_error_format_and_golden_envelope_consistency() -> None:
    app, _ = _group_app()

    @app.command()
    def status(service: str) -> None:
        typer.echo(service)

    error = UnsupportedOutputError(
        "Command 'status' does not declare a structured output contract and cannot emit JSON.",
        details={"requested_mode": "json", "supported_modes": ["auto", "human"]},
    )
    envelope = map_exception_to_envelope(error, command="status")
    assert envelope is not None
    import io

    out, err = io.StringIO(), io.StringIO()
    emit_error(
        envelope,
        output_format=ResolvedFormat.HUMAN,
        streams=StreamSet(stdout=out, stderr=err),
    )
    assert out.getvalue() == ""
    assert err.getvalue() == f"Error [UNSUPPORTED_OUTPUT_FORMAT]: {error}\n"


def test_lc_config_json_default_rejects_legacy_before_callback() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app, config=ExecutionConfig(output_mode=OutputMode.JSON))

    @app.callback()
    def root() -> None:
        return None

    @app.command()
    def status() -> None:
        raise AssertionError("legacy callback must not run")

    result = RUNNER.invoke(app, ["status"])
    assert result.exit_code == 6
    assert result.stdout == ""
    assert _error(result)["error"]["code"] == "UNSUPPORTED_OUTPUT_FORMAT"
