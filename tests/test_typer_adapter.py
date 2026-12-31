"""TC-006 Typer adapter functional, guardrail, C6, UTF-8 and export tests."""

from __future__ import annotations

import errno
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, cast

import pytest
import typer
from pydantic import BaseModel
from typer.core import TyperCommand, TyperGroup
from typer.main import get_command
from typer.testing import CliRunner

import cliforge
from cliforge import (
    CLIForge,
    CLIForgeConfigurationError,
    CLIForgeError,
    ConfirmationSpec,
    ExecutionConfig,
    OutputMode,
    adapt_typer,
)
from cliforge.errors import UnsupportedOutputError

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ALL = [
    "__version__",
    "AbortLike",
    "CLIForge",
    "CLIForgeConfigurationError",
    "CLIForgeError",
    "CommandDescriptor",
    "ConfirmationRequiredError",
    "ConfirmationSpec",
    "DiscoveryDocument",
    "ErrorCode",
    "ErrorEnvelope",
    "ExecutionConfig",
    "ExitCode",
    "ExitExceptionLike",
    "HumanRenderer",
    "OutputContract",
    "OutputMode",
    "OutputSerializationError",
    "OutputValidationError",
    "ParameterDescriptor",
    "RESERVED_EXIT_CODES",
    "ResolvedFormat",
    "SecretRedactor",
    "StreamHarness",
    "StreamSet",
    "UnsupportedOutputError",
    "UsageErrorLike",
    "UserCancelledError",
    "adapt_typer",
    "assert_clean_error_streams",
    "assert_discovery_document",
    "assert_json_error",
    "assert_json_result",
    "assert_no_raw_ansi",
    "can_prompt_interactively",
    "discover_commands",
    "emit_error",
    "enforce_confirmation",
    "is_stream_tty",
    "map_exception_to_envelope",
    "render_command_output",
    "resolve_output_format",
]


class DeployResult(BaseModel):
    service: str
    replicas: int
    status: str


def _app(config: ExecutionConfig | None = None) -> tuple[typer.Typer, CLIForge]:
    app = typer.Typer(rich_markup_mode=None)
    return app, CLIForge(app, config=config or ExecutionConfig())


def _invoke(app: typer.Typer, args: list[str], **kwargs: Any) -> Any:
    return CliRunner().invoke(app, args, **kwargs)


def _json_error(result: Any) -> dict[str, Any]:
    payload: dict[str, Any] = json.loads(
        result.stderr[result.stderr.find('{"error":') :]
    )
    return payload


def _standard_app() -> typer.Typer:
    app, forge = _app()
    calls: list[str] = []

    @app.command()
    def status(service: str) -> None:
        """Check service status."""
        calls.append(f"status:{service}")
        typer.echo(f"Service {service}: healthy")

    @forge.command(
        output_model=DeployResult,
        confirmation=ConfirmationSpec(prompt="Deploy service to production?"),
    )
    def deploy(service: str, replicas: int = 2) -> DeployResult:
        """Deploy a service to production."""
        calls.append(f"deploy:{service}:{replicas}")
        return DeployResult(service=service, replicas=replicas, status="deployed")

    return app


def test_ta_import_exact_all_and_lazy_adapter_exports() -> None:
    assert cliforge.__all__ == EXPECTED_ALL
    assert cliforge.__all__[:1] == ["__version__"]
    assert cliforge.CLIForge is CLIForge
    assert cliforge.CLIForgeConfigurationError is CLIForgeConfigurationError
    assert cliforge.adapt_typer is adapt_typer
    assert cliforge.ConfirmationSpec is ConfirmationSpec
    assert cliforge.OutputContract.__name__ == "OutputContract"
    from cliforge import adapters

    assert adapters.__all__ == ["CLIForge", "CLIForgeConfigurationError", "adapt_typer"]
    assert adapters.CLIForge is CLIForge
    with pytest.raises(AttributeError):
        assert cast(Any, cliforge).missing_export
    with pytest.raises(AttributeError):
        assert cast(Any, adapters).missing_export


def test_ta_import_isolation_in_clean_subprocess(tmp_path: Path) -> None:
    shadow = tmp_path / "cliforge"
    shadow.mkdir()
    (shadow / "__init__.py").write_text('raise RuntimeError("shadow")')
    code = """import sys
from pathlib import Path
import cliforge
import cliforge.adapters
assert Path(cliforge.__file__).resolve() == Path(sys.argv[1])
assert cliforge.__all__[:1] == ["__version__"]
assert "typer" not in sys.modules and "click" not in sys.modules
lazy = cliforge.CLIForge
assert lazy.__name__ == "CLIForge"
assert "typer" in sys.modules
"""
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            code,
            str(ROOT / "src" / "cliforge" / "__init__.py"),
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        check=True,
    )


def test_ta_wrap_preserves_existing_commands_help_and_nested_groups() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)
    nested = typer.Typer(rich_markup_mode=None)

    @nested.command()
    def list_items() -> None:
        typer.echo("items")

    app.add_typer(nested, name="users")

    @app.command()
    def ping() -> None:
        typer.echo("pong")

    assert _invoke(app, ["ping"]).stdout == "pong\n"
    assert _invoke(app, ["users", "list-items"]).stdout == "items\n"
    help_result = _invoke(app, ["--help"])
    assert help_result.exit_code == 0
    assert "ping" in help_result.stdout and "users" in help_result.stdout
    assert _invoke(app, ["users", "--help"]).exit_code == 0
    assert _invoke(app, ["ping", "--help"]).exit_code == 0


def test_ta_adapt_typer_convenience_and_config_defaults() -> None:
    app = typer.Typer(rich_markup_mode=None)
    forge = adapt_typer(app, config=ExecutionConfig(output_mode=OutputMode.JSON))
    assert isinstance(forge, CLIForge)

    @forge.command(output_model=DeployResult)
    def deploy(service: str, replicas: int = 2) -> DeployResult:
        return DeployResult(service=service, replicas=replicas, status="deployed")

    result = _invoke(app, ["api"])
    assert result.exit_code == 0
    assert json.loads(result.stdout) == {
        "command": "deploy",
        "data": {"replicas": 2, "service": "api", "status": "deployed"},
        "kind": "result",
        "ok": True,
        "protocol_version": "1.0",
    }


def test_ta_opt_dual_position_and_leaf_precedence() -> None:
    app, forge = _app()

    @forge.command(output_model=DeployResult)
    def deploy(service: str, replicas: int = 2) -> DeployResult:
        return DeployResult(service=service, replicas=replicas, status="deployed")

    @app.command()
    def legacy(service: str) -> None:
        typer.echo(f"legacy:{service}")

    cases = [
        (["--output", "json", "deploy", "api"], DeployResult),
        (["deploy", "api", "--output", "json"], DeployResult),
        (["--output", "human", "deploy", "api", "--output", "json"], DeployResult),
        (["--output", "json", "deploy", "api", "--output", "human"], str),
    ]
    for args, expected in cases:
        result = _invoke(app, args)
        assert result.exit_code == 0, (args, result.stderr)
        if expected is DeployResult:
            assert json.loads(result.stdout)["kind"] == "result"
        else:
            assert result.stdout == "replicas: 2\nservice: api\nstatus: deployed\n"
    assert _invoke(app, ["--output", "json", "legacy", "api"]).exit_code == 6
    assert _invoke(app, ["legacy", "api", "--output", "json"]).exit_code == 6
    assert _invoke(app, ["--output", "human", "legacy", "api"]).stdout == "legacy:api\n"


def test_ta_opt_yes_positions_and_validation_before_confirmation() -> None:
    app = _standard_app()
    calls: list[str] = []
    assert _invoke(app, ["deploy", "api"]).exit_code == 4
    assert _invoke(app, ["deploy", "api", "--yes", "--output", "json"]).exit_code == 0
    assert _invoke(app, ["--yes", "deploy", "api", "--output", "json"]).exit_code == 0
    bad = _invoke(app, ["deploy", "api", "--replicas", "bad", "--yes"])
    assert bad.exit_code == 2
    assert bad.stdout == ""
    assert _json_error(bad)["error"]["code"] == "VALIDATION_ERROR"

    gated = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(gated)

    @forge.command(
        output_model=DeployResult,
        confirmation=ConfirmationSpec(prompt="Deploy?"),
    )
    def deploy2(service: str, replicas: int) -> DeployResult:
        calls.append(service)
        return DeployResult(service=service, replicas=replicas, status="deployed")

    assert _invoke(gated, ["deploy2", "api", "--yes"]).exit_code == 2
    assert calls == []


def test_ta_confirmation_failure_matches_fixture_2a() -> None:
    app = _standard_app()
    result = _invoke(app, ["deploy", "api"])
    assert result.exit_code == 4
    assert result.stdout == ""
    assert (
        result.stderr.encode("utf-8")
        == (
            ROOT / "tests" / "fixtures" / "error_confirmation_required.golden.json"
        ).read_bytes()
    )


def test_ta_confirmation_interactive_and_cancel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = _standard_app()
    monkeypatch.setattr("cliforge.confirmation.is_stream_tty", lambda stream: True)
    accepted = _invoke(app, ["deploy", "api", "--output", "json"], input="  YeS \n")
    assert accepted.exit_code == 0
    assert accepted.stdout.startswith('{"command":"deploy"')
    assert accepted.stderr.count("Deploy service to production? [y/N]: ") == 1
    for response in ("n\n", "\n", "yeah\n"):
        denied = _invoke(app, ["deploy", "api"], input=response)
        assert denied.exit_code == 3
        assert _json_error(denied)["error"]["code"] == "USER_CANCELLED"
        assert denied.stdout == ""


def test_ta_out_contract_golden_result_and_errors() -> None:
    app, forge = _app()

    @forge.command(output_model=DeployResult)
    def deploy(service: str, replicas: int = 2) -> DeployResult:
        return DeployResult(service=service, replicas=replicas, status="deployed")

    @forge.command(output_model=DeployResult)
    def bad(service: str) -> Any:
        return {"service": service, "replicas": "not-int", "status": "bad"}

    good = _invoke(
        app, ["deploy", "billing-api", "--replicas", "3", "--output", "json"]
    )
    assert good.stdout == (
        ROOT / "tests" / "fixtures" / "result_deploy.golden.json"
    ).read_bytes().decode("utf-8")
    failure = _invoke(app, ["bad", "api", "--output", "json"])
    assert failure.exit_code == 5
    assert failure.stdout == ""
    assert _json_error(failure)["error"]["code"] == "OUTPUT_VALIDATION_ERROR"


def test_ta_c6_callback_returns_and_host_exits_on_group_root() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)
    calls: list[Any] = []

    @app.callback(invoke_without_command=True)
    def main() -> Any:
        value = calls.pop(0)
        if isinstance(value, BaseException):
            raise value
        return value

    @app.command()
    def noop() -> None:
        return None

    for value in (None, 0, 42):
        calls.append(value)
        result = _invoke(app, [])
        assert result.exit_code == 0, (value, result.stderr)
        assert result.stdout == "" and result.stderr == ""
    for code, expected in ((0, 0), (42, 42), (4, 1)):
        calls.append(typer.Exit(code))
        result = _invoke(app, [])
        assert result.exit_code == expected
        if code == 0:
            assert result.stderr == ""
        else:
            payload = _json_error(result)["error"]
            assert payload["exit_code"] == expected
            assert payload["code"] == "COMMAND_ERROR"


def test_ta_c6_callback_returns_and_host_exits_on_single_command_root() -> None:
    app, forge = _app()
    calls: list[Any] = []

    @forge.command()
    def lone() -> Any:
        value = calls.pop(0)
        if isinstance(value, BaseException):
            raise value
        return value

    for value in (None, 0, 42):
        calls.append(value)
        result = _invoke(app, [])
        assert result.exit_code == 0 and result.stderr == ""
    for code, expected in ((0, 0), (42, 42), (4, 1)):
        calls.append(typer.Exit(code))
        result = _invoke(app, [])
        assert result.exit_code == expected
        if code == 0:
            assert result.stderr == ""
        else:
            assert _json_error(result)["error"]["exit_code"] == expected


def test_ta_nonstandalone_preserves_typer_propagation_and_no_envelopes() -> None:
    app, forge = _app()
    calls: list[Any] = []

    @forge.command()
    def lone() -> Any:
        value = calls.pop(0)
        if isinstance(value, BaseException):
            raise value
        return value

    calls.append(42)
    ok = _invoke(app, [], catch_exceptions=False, standalone_mode=False)
    assert ok.exit_code == 0 and "error" not in ok.stderr
    calls.append(typer.Exit(42))
    host_exit = _invoke(app, [], catch_exceptions=False, standalone_mode=False)
    assert host_exit.return_value == 42 and host_exit.stderr == ""
    with pytest.raises(UnsupportedOutputError):
        _invoke(
            app, ["--output", "json"], catch_exceptions=False, standalone_mode=False
        )


def test_ta_epipe_callback_intercepted_in_both_modes() -> None:
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app)
    out_before, err_before = sys.stdout, sys.stderr

    @forge.command()
    def broken() -> None:
        raise BrokenPipeError(errno.EPIPE, "Broken pipe")

    for standalone in (True, False):
        result = _invoke(
            app,
            [],
            catch_exceptions=False,
            standalone_mode=standalone,
        )
        assert result.exit_code == 1
        assert '"kind":"error"' not in result.stderr
        assert result.stdout == ""
        assert sys.stdout is out_before and sys.stderr is err_before


def test_ta_failclosed_internal_and_group_callback_error() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)

    @app.callback()
    def root() -> None:
        raise RuntimeError("sensitive internal detail")

    @app.command()
    def noop() -> None:
        return None

    result = _invoke(app, ["noop"])
    assert result.exit_code == 10
    payload = _json_error(result)
    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert payload["error"]["command"] is None
    assert "sensitive internal detail" not in result.stderr


def test_ta_preflight_double_wrap_and_root_callback_cls() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)
    with pytest.raises(CLIForgeConfigurationError, match="already wrapped"):
        CLIForge(app)

    other = typer.Typer(rich_markup_mode=None)

    class CustomGroup(TyperGroup):
        pass

    @other.callback(cls=CustomGroup)
    def root() -> None:
        return None

    with pytest.raises(CLIForgeConfigurationError, match="root callback"):
        CLIForge(other)


def test_ta_preflight_option_collision_and_mutating_constructor_observability() -> None:
    constructed: list[str] = []

    class CustomGroup(TyperGroup):
        def __init__(self, **attrs: Any) -> None:
            constructed.append("group")
            super().__init__(**attrs)

    class CustomCommand(TyperCommand):
        def __init__(self, name: str | None, **attrs: Any) -> None:
            constructed.append("command")
            super().__init__(name, **attrs)

    app = typer.Typer(rich_markup_mode=None, cls=CustomGroup)

    @app.callback()
    def root() -> None:
        return None

    @app.command(cls=CustomCommand)
    def run() -> None:
        return None

    before = (
        id(app.info.cls),
        id(app.registered_commands[0]),
        app.registered_commands[0].cls,
    )
    before_cls = constructed.copy()
    CLIForge(app)
    assert id(app.info.cls) != before[0]
    assert id(app.registered_commands[0]) == before[1]
    assert app.registered_commands[0].cls is before[2]
    assert len(constructed) > len(before_cls)
    assert _invoke(app, ["run"]).exit_code == 0

    collision = typer.Typer(rich_markup_mode=None)

    @collision.command()
    def bad(output: str = typer.Option("x", "--output")) -> None:
        return None

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(collision)


def test_ta_decorator_prevalidates_before_registration() -> None:
    app, forge = _app()

    @forge.command(output_model=DeployResult)
    def good(service: str) -> DeployResult:
        return DeployResult(service=service, replicas=1, status="ok")

    assert len(app.registered_commands) == 1

    def bad(output: str = typer.Option("x", "--output")) -> None:
        return None

    with pytest.raises(CLIForgeConfigurationError, match="collides"):
        forge.command()(bad)
    assert len(app.registered_commands) == 1

    with pytest.raises(CLIForgeConfigurationError, match="not a TyperCommand"):
        forge.command(cls=object)(lambda: None)  # type: ignore[arg-type]
    assert len(app.registered_commands) == 1


def test_ta_version_policy(monkeypatch: pytest.MonkeyPatch) -> None:
    versions = iter(["0.29.2", "0.28.0"])

    def fake_version(name: str) -> str:
        return next(versions) if name == "typer" else "2.14.4"

    monkeypatch.setattr("cliforge.adapters.typer.metadata.version", fake_version)
    app = typer.Typer(rich_markup_mode=None)
    with pytest.warns(
        UserWarning,
        match="is unverified; compatibility is verified only with Typer 0.29.3",
    ):
        CLIForge(app)
    other = typer.Typer(rich_markup_mode=None)
    with pytest.raises(CLIForgeConfigurationError, match="outside the supported range"):
        CLIForge(other)


def test_ta_l2_teardown_keyboard_interrupt_remaps_reserved_host_exit() -> None:
    """L2: teardown KeyboardInterrupt is a reserved host exit remapped to 1.

    Typer's _main converts a teardown KeyboardInterrupt into Exit(130); CLIForge
    maps reserved host exit 130 to exit 1 with host_exit_code recorded and
    remapped_from_reserved metadata (already-ratified behaviour, not INTERRUPTED).
    """
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app)

    @app.callback()
    def root(ctx: typer.Context) -> None:
        def interrupt() -> None:
            raise KeyboardInterrupt()

        ctx.call_on_close(interrupt)

    @forge.command(output_model=DeployResult)
    def run() -> DeployResult:
        return DeployResult(service="svc", replicas=1, status="ok")

    result = _invoke(app, ["run", "--output", "json"])
    assert result.exit_code == 1
    assert result.stderr.count('"kind":"error"') == 1
    payload = _json_error(result)
    assert payload["error"]["code"] == "COMMAND_ERROR"
    assert payload["error"]["exit_code"] == 1
    assert payload["error"]["details"]["host_exit_code"] == 130
    assert payload["error"]["details"]["remapped_from_reserved"] is True
    assert payload["error"]["code"] != "INTERRUPTED"


def test_ta_l3_late_native_lone_command_unwrapped() -> None:
    """L3: a native lone command registered after adaptation runs unwrapped."""
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)

    @app.command()
    def lone() -> None:
        typer.echo("native")

    result = _invoke(app, [])
    assert result.exit_code == 0 and result.stdout == "native\n"


def test_utf_result_and_error_subprocess_bytes(tmp_path: Path) -> None:
    script = tmp_path / "cli.py"
    script.write_text(
        """import sys
sys.stdout.reconfigure(encoding="ascii", errors="strict", newline="\\r\\n")
sys.stderr.reconfigure(encoding="ascii", errors="strict", newline="\\r\\n")
import typer
from pydantic import BaseModel
from cliforge import CLIForge, CLIForgeError

class Message(BaseModel):
    text: str

app = typer.Typer(rich_markup_mode=None)
forge = CLIForge(app)

@forge.command(output_model=Message)
def hello() -> Message:
    return Message(text="café")

@app.command()
def boom() -> None:
    raise CLIForgeError("café failure")

if len(sys.argv) > 1 and sys.argv[1] == "boom":
    app(["boom"], prog_name="cli")
else:
    app(["hello", "--output", "json"], prog_name="cli")
""",
        encoding="utf-8",
    )
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "ascii"}
    ok = subprocess.run(
        [sys.executable, "-B", str(script), "hello"],
        capture_output=True,
        cwd=tmp_path,
        env=env,
        check=False,
    )
    assert ok.returncode == 0
    assert "café".encode() in ok.stdout
    assert b"\\u00e9" not in ok.stdout
    assert ok.stdout.endswith(b"\n") and b"\r\n" not in ok.stdout
    assert json.loads(ok.stdout.decode("utf-8"))["data"]["text"] == "café"
    assert ok.stderr == b""

    err = subprocess.run(
        [sys.executable, "-B", str(script), "boom"],
        capture_output=True,
        cwd=tmp_path,
        env=env,
        check=False,
    )
    assert err.returncode == 1
    assert "café failure".encode() in err.stderr
    assert b"\\u00e9" not in err.stderr
    assert err.stderr.endswith(b"\n") and b"\r\n" not in err.stderr
    assert err.stdout == b""


# ---------------------------------------------------------------------------
# F-01 / F-02: error-format precedence and teardown containment
# ---------------------------------------------------------------------------


class _TTYStringIO(io.StringIO):
    def isatty(self) -> bool:
        return True


def _invoke_direct(
    app: typer.Typer,
    args: list[str],
    *,
    stdout_tty: bool = True,
) -> tuple[Any, str, str]:
    """Invoke via the Click command with controlled TTY streams."""
    out: io.StringIO = _TTYStringIO() if stdout_tty else io.StringIO()
    err = io.StringIO()
    command = get_command(app)
    status: Any = "NO_SYSTEM_EXIT"
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out, err
    try:
        command.main(args, prog_name="cli", standalone_mode=True)
    except SystemExit as exc:
        status = exc.code
    except BaseException as exc:  # noqa: BLE001
        status = f"EXC:{type(exc).__name__}:{exc}"
    finally:
        sys.stdout, sys.stderr = old_out, old_err
    return status, out.getvalue(), err.getvalue()


def _contract_app(config: ExecutionConfig | None = None) -> typer.Typer:
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app, config=config or ExecutionConfig())

    @app.callback()
    def root() -> None:
        return None

    @forge.command(output_model=DeployResult)
    def boom() -> DeployResult:
        raise RuntimeError("boom")

    @forge.command(output_model=DeployResult)
    def invalid() -> Any:
        return {"wrong": True}

    @app.command()
    def legacy(service: str) -> None:
        typer.echo(f"legacy:{service}")

    return app


@pytest.mark.parametrize(
    ("args", "expect_json"),
    [
        (["boom", "--output", "json"], True),
        (["--output", "human", "boom", "--output", "json"], True),
        (["--output", "json", "boom", "--output", "human"], False),
        (["--output", "json", "boom"], True),
        (["boom"], False),
    ],
)
def test_f01_leaf_error_format_precedence_tty(
    args: list[str], expect_json: bool
) -> None:
    status, out, err = _invoke_direct(_contract_app(), args, stdout_tty=True)
    assert status == 10
    assert out == ""
    is_json = err.startswith('{"error"')
    assert is_json is expect_json, err
    if expect_json:
        payload = json.loads(err)
        assert payload["error"]["code"] == "INTERNAL_ERROR"
        assert err.count('"kind":"error"') == 1


@pytest.mark.parametrize(
    ("args", "expect_json"),
    [
        (["boom", "--output", "json"], True),
        (["--output", "human", "boom", "--output", "json"], True),
        (["--output", "json", "boom", "--output", "human"], False),
    ],
)
def test_f01_leaf_error_format_precedence_non_tty(
    args: list[str], expect_json: bool
) -> None:
    status, out, err = _invoke_direct(_contract_app(), args, stdout_tty=False)
    assert status == 10
    assert out == ""
    is_json = err.startswith('{"error"')
    assert is_json is expect_json, err


def test_f01_legacy_explicit_json_tty_emits_json_envelope() -> None:
    status, out, err = _invoke_direct(
        _contract_app(), ["legacy", "svc", "--output", "json"], stdout_tty=True
    )
    assert status == 6
    assert out == ""
    assert err.startswith('{"error"')
    payload = json.loads(err)
    assert payload["error"]["code"] == "UNSUPPORTED_OUTPUT_FORMAT"
    assert payload["error"]["command"] == "legacy"
    assert err.count('"kind":"error"') == 1


def test_f01_config_default_error_format() -> None:
    # config JSON -> JSON error on TTY; config HUMAN -> human error non-TTY.
    status, _out, err = _invoke_direct(
        _contract_app(ExecutionConfig(output_mode=OutputMode.JSON)),
        ["boom"],
        stdout_tty=True,
    )
    assert status == 10 and err.startswith('{"error"')
    status, _out, err = _invoke_direct(
        _contract_app(ExecutionConfig(output_mode=OutputMode.HUMAN)),
        ["boom"],
        stdout_tty=False,
    )
    assert status == 10 and err.startswith("Error [INTERNAL_ERROR]")


def test_f01_root_parse_failure_uses_config_fallback() -> None:
    # Explicit root --output cannot be resolved when the root parse fails;
    # deterministic config/auto fallback applies (no second parser).
    app = _contract_app()
    status, out, err = _invoke_direct(
        app, ["--output", "json", "--nope"], stdout_tty=True
    )
    assert status == 2
    assert out == ""
    assert err.startswith("Error [USAGE_ERROR]")  # TTY auto -> human
    status, out, err = _invoke_direct(
        _contract_app(ExecutionConfig(output_mode=OutputMode.JSON)),
        ["--output", "json", "--nope"],
        stdout_tty=True,
    )
    assert status == 2
    assert err.startswith('{"error"')  # config JSON -> JSON


def _teardown_app(
    exc_factory: Any, config: ExecutionConfig | None = None
) -> typer.Typer:
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app, config=config or ExecutionConfig())

    @app.callback()
    def root(ctx: typer.Context) -> None:
        def fail() -> None:
            raise exc_factory()

        ctx.call_on_close(fail)

    @forge.command(output_model=DeployResult)
    def run() -> DeployResult:
        return DeployResult(service="svc", replicas=1, status="ok")

    return app


def test_f02_teardown_runtime_error_structured_envelope() -> None:
    status, out, err = _invoke_direct(
        _teardown_app(lambda: RuntimeError("teardown boom")),
        ["run", "--output", "json"],
    )
    assert status == 10
    assert out.startswith('{"command":"run"')  # result already rendered
    assert err.startswith('{"error"')
    payload = json.loads(err)
    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert payload["error"]["command"] == "run"
    assert "teardown boom" not in err
    assert err.count('"kind":"error"') == 1


@pytest.mark.parametrize(
    ("factory", "code", "exit_code"),
    [
        (lambda: typer.Abort(), "USER_CANCELLED", 3),
        (lambda: typer.BadParameter("bad"), "VALIDATION_ERROR", 2),
        (lambda: CLIForgeError("domain"), "COMMAND_ERROR", 1),
        (lambda: OSError(5, "io"), "INTERNAL_ERROR", 10),
        (lambda: ValueError("val"), "INTERNAL_ERROR", 10),
    ],
)
def test_f02_teardown_exception_matrix(factory: Any, code: str, exit_code: int) -> None:
    status, _out, err = _invoke_direct(
        _teardown_app(factory), ["run", "--output", "json"]
    )
    assert status == exit_code, (status, err)
    assert err.startswith('{"error"')
    payload = json.loads(err)
    assert payload["error"]["code"] == code
    assert payload["error"]["command"] == "run"
    assert err.count('"kind":"error"') == 1


def test_f02_teardown_eof_error_maps_to_cancelled() -> None:
    # Typer converts a teardown EOFError into Abort; CLIForge maps it to
    # USER_CANCELLED. Typer writes one upstream blank newline to stderr before
    # the CLIForge envelope (accepted side effect); no traceback leaks.
    status, _out, err = _invoke_direct(
        _teardown_app(lambda: EOFError()), ["run", "--output", "json"]
    )
    assert status == 3
    body = err.lstrip("\n")
    assert body.startswith('{"error"')
    payload = json.loads(body)
    assert payload["error"]["code"] == "USER_CANCELLED"
    assert body.count('"kind":"error"') == 1
    assert "EOFError" not in err and "Traceback" not in err


def test_f02_teardown_system_exit_passes_through() -> None:
    status, _out, err = _invoke_direct(
        _teardown_app(lambda: SystemExit(9)), ["run", "--output", "json"]
    )
    assert status == 9
    assert err == ""  # no envelope; host SystemExit not swallowed
    assert '"kind":"error"' not in err


def test_f02_teardown_epipe_preserves_l1() -> None:
    status, _out, err = _invoke_direct(
        _teardown_app(lambda: BrokenPipeError(errno.EPIPE, "pipe")),
        ["run", "--output", "json"],
    )
    assert status == 1
    assert '"kind":"error"' not in err  # no envelope for L1 teardown EPIPE


def test_f02_teardown_format_honors_provenance() -> None:
    # Teardown Exit(7) with leaf --output json on TTY -> JSON envelope (not human).
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app)

    @app.callback()
    def root(ctx: typer.Context) -> None:
        def fail() -> None:
            raise typer.Exit(7)

        ctx.call_on_close(fail)

    @forge.command(output_model=DeployResult)
    def run() -> DeployResult:
        return DeployResult(service="svc", replicas=1, status="ok")

    status, _out, err = _invoke_direct(
        app, ["run", "--output", "json"], stdout_tty=True
    )
    assert status == 7
    assert err.startswith('{"error"')
    payload = json.loads(err)
    assert payload["error"]["code"] == "COMMAND_ERROR"
    assert payload["error"]["details"]["host_exit_code"] == 7
    assert payload["error"]["command"] == "run"
    assert err.count('"kind":"error"') == 1


def test_f02_exactly_once_on_chained_failure() -> None:
    # A command failure followed by a raising teardown callback emits one envelope.
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app)

    @app.callback()
    def root(ctx: typer.Context) -> None:
        def fail() -> None:
            raise RuntimeError("teardown after failure")

        ctx.call_on_close(fail)

    @forge.command(output_model=DeployResult)
    def boom() -> DeployResult:
        raise RuntimeError("command failure")

    result = _invoke(app, ["boom", "--output", "json"])
    assert result.exit_code == 10
    assert result.stderr.count('"kind":"error"') == 1


def test_f02_nonstandalone_teardown_propagates() -> None:
    app = _teardown_app(lambda: RuntimeError("teardown boom"))
    with pytest.raises(RuntimeError):
        _invoke(app, ["run"], catch_exceptions=False, standalone_mode=False)


# ---------------------------------------------------------------------------
# F-03: recursive and late-registration collision refusal
# ---------------------------------------------------------------------------


def test_f03_depth2_leaf_name_collision_refused() -> None:
    app = typer.Typer(rich_markup_mode=None)

    @app.callback()
    def root() -> None:
        return None

    s1 = typer.Typer(rich_markup_mode=None)
    s2 = typer.Typer(rich_markup_mode=None)

    @s2.command()
    def leaf(output: str = typer.Option("host", "--result")) -> None:
        typer.echo("leaf")

    s1.add_typer(s2, name="inner")
    app.add_typer(s1, name="outer")
    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(app)


def test_f03_depth2_leaf_flag_collision_refused() -> None:
    app = typer.Typer(rich_markup_mode=None)

    @app.callback()
    def root() -> None:
        return None

    s1 = typer.Typer(rich_markup_mode=None)
    s2 = typer.Typer(rich_markup_mode=None)

    @s2.command()
    def leaf(result: str = typer.Option("host", "--output")) -> None:
        typer.echo("leaf")

    s1.add_typer(s2, name="inner")
    app.add_typer(s1, name="outer")
    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(app)


def test_f03_depth2_subgroup_callback_collision_refused() -> None:
    app = typer.Typer(rich_markup_mode=None)

    @app.callback()
    def root() -> None:
        return None

    s1 = typer.Typer(rich_markup_mode=None)
    s2 = typer.Typer(rich_markup_mode=None)

    @s2.callback()
    def inner_cb(output: str = typer.Option("default", "--output")) -> None:
        typer.echo("inner")

    @s2.command()
    def leaf() -> None:
        typer.echo("leaf")

    s1.add_typer(s2, name="inner")
    app.add_typer(s1, name="outer")
    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(app)


def test_f03_late_native_command_collision_refused_before_callback() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)
    calls: list[str] = []

    @app.callback()
    def root() -> None:
        return None

    @app.command()
    def good() -> None:
        calls.append("good")

    @app.command()
    def late(result: str = typer.Option("host", "--output")) -> None:
        calls.append("late")

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        get_command(app)
    assert calls == []


def test_f03_late_native_command_no_collision_still_wrapped() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)

    @app.callback()
    def root() -> None:
        return None

    @app.command()
    def late(name: str = "x") -> None:
        typer.echo(f"late:{name}")

    result = _invoke(app, ["late", "--name", "z"])
    assert result.exit_code == 0 and result.stdout == "late:z\n"


# ---------------------------------------------------------------------------
# F-05: custom stream contract
# ---------------------------------------------------------------------------


def test_f05_ascii_custom_stream_fails_closed() -> None:
    class AsciiStream(io.TextIOBase):
        def __init__(self) -> None:
            self.buf = io.StringIO()

        def write(self, s: str) -> int:
            s.encode("ascii", errors="strict")
            return self.buf.write(s)

        def flush(self) -> None:
            self.buf.flush()

        def isatty(self) -> bool:
            return False

    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app)

    @forge.command(output_model=DeployResult)
    def hello() -> DeployResult:
        return DeployResult(service="café", replicas=1, status="ok")

    out_stream = AsciiStream()
    err_stream = io.StringIO()
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out_stream, err_stream
    status: Any = "NO_SYSTEM_EXIT"
    try:
        command = get_command(app)
        try:
            command.main(["--output", "json"], prog_name="cli", standalone_mode=True)
        except SystemExit as exc:
            status = exc.code
        except BaseException as exc:  # noqa: BLE001
            status = f"EXC:{type(exc).__name__}:{exc}"
    finally:
        sys.stdout, sys.stderr = old_out, old_err
    assert status == 10
    assert out_stream.buf.getvalue() == ""
    assert err_stream.getvalue().startswith('{"error"')
    assert json.loads(err_stream.getvalue())["error"]["code"] == "INTERNAL_ERROR"


def test_f05_streams_not_replaced() -> None:
    app = _contract_app()
    out_before, err_before = sys.stdout, sys.stderr
    _invoke(app, ["legacy", "svc", "--output", "human"])
    assert sys.stdout is out_before and sys.stderr is err_before


# ---------------------------------------------------------------------------
# F-06: leaf command attribution
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("args", "code", "command"),
    [
        (["deploy", "api", "--replicas", "bad"], "VALIDATION_ERROR", "deploy"),
        (["deploy", "api", "--nope"], "USAGE_ERROR", "deploy"),
        (["deploy"], "VALIDATION_ERROR", "deploy"),
    ],
)
def test_f06_leaf_parse_errors_carry_command_path(
    args: list[str], code: str, command: str
) -> None:
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app)

    @app.callback()
    def root() -> None:
        return None

    @forge.command(output_model=DeployResult)
    def deploy(service: str, replicas: int = 2) -> DeployResult:
        return DeployResult(service=service, replicas=replicas, status="ok")

    result = _invoke(app, args)
    assert result.exit_code == 2
    payload = _json_error(result)
    assert payload["error"]["code"] == code
    assert payload["error"]["command"] == command


def test_f06_nested_leaf_path_preserved() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)
    nested = typer.Typer(rich_markup_mode=None)

    @nested.command()
    def create(name: str) -> None:
        typer.echo(name)

    app.add_typer(nested, name="users")
    result = _invoke(app, ["users", "create", "bob", "--nope"])
    assert result.exit_code == 2
    payload = _json_error(result)
    assert payload["error"]["code"] == "USAGE_ERROR"
    assert payload["error"]["command"] == "users create"


def test_f06_root_parse_failure_keeps_null_command() -> None:
    app = _contract_app()
    result = _invoke(app, ["--nope"])
    assert result.exit_code == 2
    payload = _json_error(result)
    assert payload["error"]["command"] is None


def test_f06_group_callback_failure_keeps_null_command() -> None:
    app = typer.Typer(rich_markup_mode=None)
    CLIForge(app)

    @app.callback()
    def root() -> None:
        raise RuntimeError("group failure")

    @app.command()
    def noop() -> None:
        return None

    result = _invoke(app, ["noop"])
    assert result.exit_code == 10
    payload = _json_error(result)
    assert payload["error"]["command"] is None


def test_f06_lone_parse_failure_attributes_command_name() -> None:
    app = typer.Typer(rich_markup_mode=None)
    forge = CLIForge(app)

    @forge.command(output_model=DeployResult)
    def deploy(service: str, replicas: int = 2) -> DeployResult:
        return DeployResult(service=service, replicas=replicas, status="ok")

    result = _invoke(app, ["--replicas", "bad"])
    assert result.exit_code == 2
    payload = _json_error(result)
    assert payload["error"]["command"] == "deploy"
