"""TC-006 pinned Typer 0.29.3 compatibility suite (37 tests).

Compatibility IDs T1-T6, C1a-C1b, C2-C11, P1, G1-G8, L1-L3.
P1 CliRunner extras are test-only and are not part of the production probe.
"""

from __future__ import annotations

import errno
import inspect
import json
import os
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from typing import Any

import pytest
import typer
from pydantic import BaseModel
from typer.core import TyperCommand, TyperGroup
from typer.main import get_command, get_group
from typer.testing import CliRunner

from cliforge import (
    CLIForge,
    CLIForgeConfigurationError,
    ConfirmationSpec,
)
from cliforge.adapters import typer as adapter_module

ROOT = Path(__file__).resolve().parents[1]
RUNNER = CliRunner()


class DeployResult(BaseModel):
    service: str
    replicas: int
    status: str


def _plain_app() -> typer.Typer:
    return typer.Typer(rich_markup_mode=None)


def _group_with_forge() -> tuple[typer.Typer, CLIForge]:
    app = _plain_app()
    forge = CLIForge(app)

    @app.callback()
    def root() -> None:
        return None

    @app.command()
    def status(service: str) -> None:
        typer.echo(service)

    return app, forge


def _wrapped_group() -> typer.Typer:
    return _group_with_forge()[0]


def _snapshot(app: typer.Typer) -> tuple[Any, ...]:
    callback = app.registered_callback
    return (
        id(app),
        id(app.info),
        repr(app.info.cls),
        id(app.info.cls),
        repr(app.info.context_settings),
        id(app.info.context_settings),
        id(callback),
        None if callback is None else repr(callback.cls),
        tuple(
            (
                id(info),
                id(info.callback),
                repr(info.cls),
                id(info.cls),
                repr(info.context_settings),
                id(info.context_settings),
            )
            for info in app.registered_commands
        ),
    )


def _error(result: Any) -> dict[str, Any]:
    payload: dict[str, Any] = json.loads(
        result.stderr[result.stderr.find('{"error":') :]
    )
    return payload


# --- A. Surface pins (17) ---


def test_SP_V1_pinned_typer_version() -> None:
    assert metadata.version("typer") == "0.29.3"


def test_SP_T1_get_group_shape_and_read_only() -> None:
    app = _plain_app()

    @app.command()
    def run() -> None:
        return None

    before = _snapshot(app)
    group = get_group(app)
    assert isinstance(group, TyperGroup)
    assert _snapshot(app) == before
    assert "run" in group.commands


def test_SP_T2_info_and_typerinfo_cls() -> None:
    app = _plain_app()
    assert hasattr(app, "info")
    assert hasattr(app.info, "cls")
    CLIForge(app)
    assert isinstance(app.info.cls, type)
    assert issubclass(app.info.cls, _adapter_group_cls())


def test_SP_T3_registered_callback_read() -> None:
    app = _plain_app()
    assert app.registered_callback is None

    @app.callback()
    def root() -> None:
        return None

    assert app.registered_callback is not None
    assert app.registered_callback.callback is root


def test_SP_T4_registered_commands_and_commandinfo_cls() -> None:
    app = _plain_app()
    forge = CLIForge(app)

    @forge.command()
    def lone() -> None:
        return None

    assert len(app.registered_commands) == 1
    assert isinstance(app.registered_commands[0].cls, type)
    assert issubclass(app.registered_commands[0].cls, _adapter_lone_cls())


def test_SP_T5T6_typer_core_group_and_command() -> None:
    group = get_group(_plain_app())
    assert isinstance(group, TyperGroup)
    assert TyperGroup.__mro__ != TyperCommand.__mro__
    assert callable(TyperGroup.invoke) and callable(TyperCommand.invoke)
    assert callable(TyperGroup.main) and callable(TyperCommand.main)


def test_SP_C1a_typergroup_init() -> None:
    params = inspect.signature(TyperGroup.__init__).parameters
    assert next(iter(params)) == "self"
    assert {
        "commands",
        "suggest_commands",
        "invoke_without_command",
        "result_callback",
    }.issubset(params)
    assert all(
        p.kind is inspect.Parameter.KEYWORD_ONLY
        for p in list(params.values())[1:]
        if p.kind is not inspect.Parameter.VAR_KEYWORD
    )


def test_SP_C1b_typercommand_init() -> None:
    params = inspect.signature(TyperCommand.__init__).parameters
    assert list(params)[:2] == ["self", "name"]
    assert {"context_settings", "callback", "params", "rich_markup_mode"}.issubset(
        params
    )


def test_SP_C2_command_params_append() -> None:
    command = get_group(_wrapped_group()).commands["status"]
    assert isinstance(command.params, list)
    count = len(command.params)
    command.params.append(command.params[0])
    assert len(command.params) == count + 1


def test_SP_C3_typergroup_commands_mapping() -> None:
    app = _wrapped_group()
    group = get_group(app)
    assert isinstance(group.commands, dict)
    assert set(group.commands) == {"status"}
    assert "_CliforgeLeaf" in type(group.commands["status"]).__name__


def test_SP_C4_make_context_parsing() -> None:
    app = _wrapped_group()
    group = get_group(app)
    ctx = group.make_context("cli", ["--help"], resilient_parsing=True)
    assert ctx.command is group
    ctx.close()


def test_SP_C5_invoke_paths() -> None:
    app = _wrapped_group()
    group = get_group(app)
    assert type(group).__mro__[1].__name__ == "_CliforgeGroup"
    assert type(group.commands["status"]).__mro__[1].__name__ == "_CliforgeLeaf"


def test_SP_C6_main_standalone_and_nonstandalone() -> None:
    app = _wrapped_group()
    group = get_group(app)
    ok = RUNNER.invoke(app, ["status", "api"])
    assert ok.exit_code == 0 and ok.stdout == "api\n"
    assert group.main(["status", "api"], standalone_mode=False) is None


def test_SP_C7_callback_wrapped() -> None:
    def original() -> None:
        return None

    wrapped = TyperCommand("c", callback=original)
    assert wrapped.callback is original
    assert getattr(wrapped.callback, "__wrapped__", wrapped.callback) is original


def test_SP_C8_vendored_parameter_and_command_attrs() -> None:
    app = _wrapped_group()
    group = get_group(app)
    command = group.commands["status"]
    assert command.name == "status"
    opts: set[str] = set()
    for param in command.params:
        assert isinstance(param.name, str)
        opts.update(param.opts)
        opts.update(param.secondary_opts)
    assert {"--output", "--yes"}.issubset(opts)


def test_SP_C9_main_nonstandalone_contract() -> None:
    app = _plain_app()

    @app.command()
    def run(count: int) -> None:
        if count == 42:
            raise typer.Exit(42)
        typer.echo(count)

    assert (
        RUNNER.invoke(
            app, ["42"], standalone_mode=False, catch_exceptions=False
        ).return_value
        == 42
    )
    with pytest.raises(typer.BadParameter):
        RUNNER.invoke(app, ["bad"], standalone_mode=False, catch_exceptions=False)


def test_SP_C10C11_eager_first_and_no_interspersed_args() -> None:
    app = _wrapped_group()
    group = get_group(app)
    assert TyperGroup.allow_interspersed_args is False
    params = group.get_params(group.make_context("cli", [], resilient_parsing=True))
    assert [param.name for param in params[:2]] == ["output", "yes"]
    assert RUNNER.invoke(app, ["--output", "human", "status", "api"]).stdout == "api\n"


# --- B. Guardrail tests (11) ---


def test_GR_1_double_wrap_refused() -> None:
    app = _plain_app()
    CLIForge(app)
    with pytest.raises(CLIForgeConfigurationError, match="already wrapped"):
        CLIForge(app)


def test_GR_2_root_callback_cls_refused() -> None:
    app = _plain_app()

    class CustomRoot(TyperGroup):
        pass

    @app.callback(cls=CustomRoot)
    def root() -> None:
        return None

    with pytest.raises(CLIForgeConfigurationError, match="root callback"):
        CLIForge(app)


def test_GR_3_option_collision_refused() -> None:
    app = _plain_app()

    @app.command()
    def status(output: str = typer.Option("x", "--output")) -> None:
        return None

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(app)


def test_GR_4_probe_failure_and_warning_wording(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected = (
        "CLIForge: Typer 0.29.2 is unverified; compatibility is verified only "
        "with Typer 0.29.3. A runtime surface probe will be performed, but "
        "compatibility is not guaranteed."
    )
    monkeypatch.setattr(
        "cliforge.adapters.typer.metadata.version",
        lambda name: "0.29.2" if name == "typer" else "2.14.4",
    )

    def fail_probe() -> None:
        raise CLIForgeConfigurationError(
            "CLIForge compatibility probe failed: missing typer.core.TyperGroup"
        )

    monkeypatch.setattr(adapter_module, "_probe_surface", fail_probe)
    app = _plain_app()
    before = _snapshot(app)
    with (
        pytest.warns(UserWarning) as caught,
        pytest.raises(CLIForgeConfigurationError, match="typer.core.TyperGroup"),
    ):
        CLIForge(app)
    assert str(caught[0].message) == expected
    assert _snapshot(app) == before


def test_GR_5_custom_host_group_class_preserved() -> None:
    class CustomGroup(TyperGroup):
        pass

    app = typer.Typer(rich_markup_mode=None, cls=CustomGroup)
    CLIForge(app)

    @app.callback()
    def root() -> None:
        return None

    @app.command()
    def run() -> None:
        return None

    names = [cls.__name__ for cls in type(get_group(app)).__mro__]
    assert "CustomGroup" in names and "_CliforgeGroup" in names


def test_GR_6_mutation_budget_snapshot() -> None:
    custom_settings = {"help_option_names": ["-h", "--help"]}
    fresh = typer.Typer(rich_markup_mode=None, context_settings=custom_settings)

    @fresh.callback()
    def root() -> None:
        return None

    @fresh.command(context_settings=custom_settings)
    def status() -> None:
        return None

    before = _snapshot(fresh)
    CLIForge(fresh)
    after = _snapshot(fresh)
    assert after[0:2] == before[0:2]
    assert after[4:] == before[4:]
    assert after[3] != before[3]

    app = typer.Typer(rich_markup_mode=None, context_settings=custom_settings)
    CLIForge(app)

    @app.callback()
    def root2() -> None:
        return None

    @app.command(context_settings=custom_settings)
    def status2() -> None:
        return None

    before_refusal = _snapshot(app)
    with pytest.raises(CLIForgeConfigurationError):
        CLIForge(app)
    assert _snapshot(app) == before_refusal
    assert app.registered_commands[0].context_settings is custom_settings


def test_GR_7_preflight_context_settings_untouched_and_get_command_pin() -> None:
    settings = {"help_option_names": ["-h", "--help"]}
    app = typer.Typer(rich_markup_mode=None, context_settings=settings)

    @app.command()
    def run() -> None:
        return None

    before = _snapshot(app)
    get_group(app)
    assert _snapshot(app) == before
    assert app.registered_commands[0].context_settings is None
    throwaway = typer.Typer(rich_markup_mode=None, context_settings=settings)

    @throwaway.command()
    def other() -> None:
        return None

    get_command(throwaway)
    assert throwaway.registered_commands[0].context_settings == settings


def test_GR_8_custom_command_preserved_and_non_typer_refused() -> None:
    class CustomCommand(TyperCommand):
        pass

    app = _plain_app()
    CLIForge(app)

    @app.callback()
    def root() -> None:
        return None

    @app.command(cls=CustomCommand)
    def run() -> None:
        return None

    leaf = get_group(app).commands["run"]
    names = [cls.__name__ for cls in type(leaf).__mro__]
    assert "CustomCommand" in names and "_CliforgeLeaf" in names

    other = _plain_app()

    @other.callback()
    def root2() -> None:
        return None

    @other.command()
    def bad() -> None:
        return None

    other.registered_commands[0].cls = object  # type: ignore[assignment]
    before = _snapshot(other)
    with pytest.raises(CLIForgeConfigurationError, match="not a TyperCommand"):
        CLIForge(other)
    assert _snapshot(other) == before


def test_GR_9_layout_incompatible_command_refused() -> None:
    class HostileCommand(TyperCommand):
        def __setattr__(self, name: str, value: Any) -> None:
            if name == "__class__":
                raise TypeError("incompatible layout")
            super().__setattr__(name, value)

    app = _plain_app()

    @app.callback()
    def root() -> None:
        return None

    @app.command(cls=HostileCommand)
    def run() -> None:
        return None

    before = _snapshot(app)
    with pytest.raises(
        CLIForgeConfigurationError, match="incompatible in-place class layout"
    ):
        CLIForge(app)
    assert _snapshot(app) == before


def test_GR_10_callback_epipe_interception() -> None:
    app = _wrapped_group()

    @app.command()
    def broken() -> None:
        raise BrokenPipeError(errno.EPIPE, "Broken pipe")

    result = RUNNER.invoke(app, ["broken"], catch_exceptions=False)
    assert result.exit_code == 1
    assert result.stdout == ""
    assert '"kind":"error"' not in result.stderr
    # G4-B (ratified): Typer 0.29.3's native _main handler installs
    # PacifyFlushWrapper on both streams for errno.EPIPE and persists it
    # until shutdown (nested on repeated EPIPE); CliRunner restores the
    # process streams on exit, so the identity guarantee asserted here
    # previously no longer applies to the EPIPE path. Wrapper
    # installation/persistence is verified in real subprocesses by
    # test_GR_11_teardown_epipe_limitation_subprocess (teardown) and by
    # test_ta_epipe_installs_pacify_wrappers_and_nests (callback).


def test_GR_11_teardown_epipe_limitation_subprocess(tmp_path: Path) -> None:
    script = tmp_path / "teardown_epipe.py"
    script.write_text(
        """import errno, os, sys, typer
from cliforge import CLIForge

app = typer.Typer(rich_markup_mode=None)
CLIForge(app)

@app.callback()
def root(ctx: typer.Context) -> None:
    def fail() -> None:
        raise BrokenPipeError(errno.EPIPE, "Broken pipe")
    ctx.call_on_close(fail)

@app.command()
def run() -> None:
    return None

original_stderr = sys.stderr
try:
    app(["run"], prog_name="cli")
except SystemExit as exc:
    os.write(2, f"EXIT={exc.code} STDOUT={type(sys.stdout).__name__} STDERR={type(sys.stderr).__name__}\\n".encode())
""",
        encoding="utf-8",
    )
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, "-B", str(script)],
        capture_output=True,
        cwd=tmp_path,
        env=env,
        check=False,
    )
    text = proc.stderr.decode("utf-8", errors="replace")
    assert "EXIT=1" in text
    assert "STDOUT=PacifyFlushWrapper" in text
    assert "STDERR=PacifyFlushWrapper" in text
    assert '"kind":"error"' not in text


# --- C. Typer-interaction pins (9) ---


def test_IN_1_host_callbacks_and_registration_unchanged() -> None:
    def command() -> None:
        return None

    app = _plain_app()
    app.command()(command)
    before = _snapshot(app)
    CLIForge(app)
    after = _snapshot(app)
    assert after[0:2] == before[0:2]
    assert after[4:6] == before[4:6]
    assert [(row[0], row[1], row[4], row[5]) for row in after[8]] == [
        (row[0], row[1], row[4], row[5]) for row in before[8]
    ]
    assert after[3] != before[3]


def test_IN_2_every_leaf_carries_both_options() -> None:
    app = _wrapped_group()

    @app.command()
    def extra() -> None:
        return None

    for command in get_group(app).commands.values():
        opts = {
            opt
            for param in command.params
            for opt in (*param.opts, *param.secondary_opts)
        }
        assert {"--output", "--yes"}.issubset(opts)


def test_IN_3_usage_error_interception() -> None:
    app = _wrapped_group()
    result = RUNNER.invoke(app, ["status"])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert _error(result)["error"]["code"] == "VALIDATION_ERROR"


def test_IN_4_help_and_completion() -> None:
    app = _wrapped_group()
    help_result = RUNNER.invoke(app, ["--help"])
    assert help_result.exit_code == 0
    assert "status" in help_result.stdout
    completion = RUNNER.invoke(
        app,
        [],
        prog_name="cli",
        env={
            "_CLI_COMPLETE": "source_bash",
            "_TYPER_COMPLETE_TEST_DISABLE_SHELL_DETECTION": "1",
        },
    )
    assert completion.exit_code == 0
    assert "_cli_completion" in completion.stdout


def test_IN_5_leaf_over_root_precedence() -> None:
    app, forge = _group_with_forge()

    @forge.command(output_model=DeployResult)
    def deploy(service: str, replicas: int = 2) -> DeployResult:
        return DeployResult(service=service, replicas=replicas, status="deployed")

    root_json = RUNNER.invoke(app, ["--output", "json", "deploy", "api"])
    assert root_json.exit_code == 0 and json.loads(root_json.stdout)["kind"] == "result"
    leaf_human = RUNNER.invoke(
        app, ["--output", "json", "deploy", "api", "--output", "human"]
    )
    assert (
        leaf_human.exit_code == 0
        and leaf_human.stdout == "replicas: 2\nservice: api\nstatus: deployed\n"
    )


def test_IN_6_single_envelope_and_zero_stdout_on_failure() -> None:
    app = _wrapped_group()
    result = RUNNER.invoke(app, ["status", "api", "--output", "json"])
    assert result.exit_code == 6
    assert result.stdout == ""
    assert result.stderr.count('"kind":"error"') == 1
    assert _error(result)["error"]["code"] == "UNSUPPORTED_OUTPUT_FORMAT"


def test_IN_7_exactly_once_callback_and_confirmation() -> None:
    counts: dict[str, int] = {}

    def make() -> typer.Typer:
        app, forge = _group_with_forge()
        spec = ConfirmationSpec(prompt="Deploy?")

        @forge.command(output_model=DeployResult, confirmation=spec)
        def deploy(service: str, replicas: int = 2) -> Any:
            counts["callback"] += 1
            if counts["callback"] == 2:
                raise RuntimeError("boom")
            if counts["callback"] == 3:
                return {"service": service, "replicas": "bad", "status": "x"}
            return DeployResult(service=service, replicas=replicas, status="deployed")

        return app

    counts["callback"] = 0
    ok = RUNNER.invoke(make(), ["deploy", "api", "--yes", "--output", "json"])
    assert ok.exit_code == 0 and counts["callback"] == 1

    counts["callback"] = 1
    raised = RUNNER.invoke(make(), ["deploy", "api", "--yes", "--output", "json"])
    assert raised.exit_code == 10 and counts["callback"] == 2
    assert raised.stderr.count('"kind":"error"') == 1

    counts["callback"] = 2
    render_fail = RUNNER.invoke(make(), ["deploy", "api", "--yes", "--output", "json"])
    assert render_fail.exit_code == 5 and counts["callback"] == 3
    assert render_fail.stderr.count('"kind":"error"') == 1

    counts["callback"] = 0
    refused = RUNNER.invoke(make(), ["deploy", "api", "--output", "json"])
    assert refused.exit_code == 4 and counts["callback"] == 0
    assert "Deploy? [y/N]: " not in refused.stderr

    counts["callback"] = 0
    invalid = RUNNER.invoke(make(), ["deploy", "api", "--replicas", "bad", "--yes"])
    assert invalid.exit_code == 2 and counts["callback"] == 0


def test_IN_8_exactly_one_envelope_including_group_callback_null() -> None:
    app, _ = _group_with_forge()
    result = RUNNER.invoke(app, ["--output", "json", "status", "api"])
    assert result.exit_code == 6
    assert result.stderr.count('"kind":"error"') == 1

    group_failure = _plain_app()

    @group_failure.callback()
    def root() -> None:
        raise RuntimeError("group failure")

    @group_failure.command()
    def noop() -> None:
        return None

    CLIForge(group_failure)
    failed = RUNNER.invoke(group_failure, ["noop"])
    assert failed.exit_code == 10
    assert failed.stderr.count('"kind":"error"') == 1
    assert _error(failed)["error"]["command"] is None


def test_IN_9_single_command_root_main_paths() -> None:
    app, _forge = _group_with_forge()
    assert len(app.registered_commands) == 1
    assert isinstance(app.registered_commands[0].cls, type)
    assert not issubclass(app.registered_commands[0].cls, _adapter_lone_cls())
    lone_app = _plain_app()
    lone_forge = CLIForge(lone_app)

    @lone_forge.command(output_model=DeployResult)
    def lone(service: str, replicas: int = 2) -> DeployResult:
        return DeployResult(service=service, replicas=replicas, status="deployed")

    success = RUNNER.invoke(lone_app, ["api", "--yes", "--output", "json"])
    assert success.exit_code == 0 and json.loads(success.stdout)["kind"] == "result"
    usage = RUNNER.invoke(lone_app, ["api", "--replicas", "bad", "--yes"])
    assert usage.exit_code == 2 and usage.stdout == ""
    completion = RUNNER.invoke(
        lone_app,
        [],
        prog_name="cli",
        env={
            "_CLI_COMPLETE": "source_bash",
            "_TYPER_COMPLETE_TEST_DISABLE_SHELL_DETECTION": "1",
        },
    )
    assert completion.exit_code == 0 and "_cli_completion" in completion.stdout


def _adapter_group_cls() -> type[Any]:
    return adapter_module._CliforgeGroup


def _adapter_lone_cls() -> type[Any]:
    return adapter_module._CliforgeLone
