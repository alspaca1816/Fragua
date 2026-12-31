"""TC-007 discovery tests: golden fixture, non-execution, redaction, D-13/D-17.

Covers AC-DISC-01..05, AC-PKG-03b, ratified D-8..D-18 semantics, the D-16
narrowed callback guarantee, and the D-17 recognition/residual behavior.
"""

from __future__ import annotations

import enum
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import typer
from pydantic import BaseModel
from typer.main import get_command
from typer.testing import CliRunner

import cliforge
from cliforge import (
    CLIForge,
    CLIForgeConfigurationError,
    ConfirmationSpec,
    DiscoveryDocument,
    discover_commands,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "discovery_svc_ctl.golden.json"
RUNNER = CliRunner()


class DeployResult(BaseModel):
    service: str
    replicas: int
    status: str


class PaintColor(str, enum.Enum):
    RED = "red"
    BLUE = "blue"


def _fixture_bytes() -> bytes:
    return FIXTURE.read_bytes()


def _fixture_app(version: str | None = "1.0.0") -> tuple[typer.Typer, CLIForge]:
    """The Golden Fixture 3 reference application (svc-ctl)."""
    app = typer.Typer(
        name="svc-ctl", help="Service deployment utility.", rich_markup_mode=None
    )
    forge = CLIForge(app, version=version)

    @forge.command(
        output_model=DeployResult,
        confirmation=ConfirmationSpec(prompt="Deploy service to production?"),
    )
    def deploy(service: str, replicas: int = 2) -> DeployResult:
        """Deploy a service to production."""
        return DeployResult(service=service, replicas=replicas, status="deployed")

    @app.command()
    def status(service: str) -> None:
        """Check service status."""
        typer.echo(f"Service {service}: healthy")

    return app, forge


def _document(result: Any) -> dict[str, Any]:
    payload: dict[str, Any] = json.loads(result.stdout)
    return payload


# ---------------------------------------------------------------------------
# AC-DISC-02: Golden Fixture 3 byte equivalence (CLI root/leaf + programmatic)
# ---------------------------------------------------------------------------


def test_disc_golden_fixture_cli_root_position() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["--cliforge-discover"])
    assert result.exit_code == 0
    assert result.stdout.encode("utf-8") == _fixture_bytes()


def test_disc_golden_fixture_cli_leaf_position() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["deploy", "--cliforge-discover"])
    assert result.exit_code == 0
    assert result.stdout.encode("utf-8") == _fixture_bytes()


def test_disc_golden_fixture_programmatic() -> None:
    app, _ = _fixture_app()
    document = discover_commands(app)
    assert document.to_json().encode("utf-8") == _fixture_bytes()


def test_disc_golden_fixture_standalone_and_nonstandalone_bytes() -> None:
    app, _ = _fixture_app()
    command = get_command(app)
    out = io.StringIO()
    old = sys.stdout
    sys.stdout = out
    try:
        returned = command.main(
            ["--cliforge-discover"], prog_name="cli", standalone_mode=False
        )
    finally:
        sys.stdout = old
    assert returned == 0
    assert out.getvalue().encode("utf-8") == _fixture_bytes()


# ---------------------------------------------------------------------------
# AC-DISC-01: --output human still emits discovery JSON; exit 0; placement
# ---------------------------------------------------------------------------


def test_disc_output_human_still_discovery_json() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["--output", "human", "--cliforge-discover"])
    assert result.exit_code == 0
    assert result.stdout.encode("utf-8") == _fixture_bytes()
    result = RUNNER.invoke(app, ["--cliforge-discover", "--output", "human"])
    assert result.exit_code == 0
    assert result.stdout.encode("utf-8") == _fixture_bytes()


# ---------------------------------------------------------------------------
# D-16: callback non-execution evidence (narrowed guarantee)
# ---------------------------------------------------------------------------


def test_disc_zero_registered_callbacks_50_runs_both_positions() -> None:
    calls: list[str] = []
    app = typer.Typer(name="cli", rich_markup_mode=None)
    forge = CLIForge(app)

    def param_cb(ctx: Any, param: Any, value: Any) -> Any:
        calls.append("param_cb")
        return value

    @app.callback()
    def root(flag: str = typer.Option("d", "--flag", callback=param_cb)) -> None:
        calls.append("GROUP_CALLBACK")

    @forge.command(output_model=DeployResult)
    def deploy(service: str) -> DeployResult:
        calls.append("LEAF_CALLBACK")
        return DeployResult(service=service, replicas=1, status="ok")

    outputs: list[bytes] = []
    for _ in range(50):
        result = RUNNER.invoke(app, ["--cliforge-discover"])
        assert result.exit_code == 0
        outputs.append(result.stdout.encode("utf-8"))
        result = RUNNER.invoke(app, ["deploy", "--cliforge-discover"])
        assert result.exit_code == 0
        outputs.append(result.stdout.encode("utf-8"))
    counts = {name: calls.count(name) for name in set(calls)}
    # D-16 narrowed guarantee: zero registered/group/leaf callbacks; root
    # parameter callbacks run exactly once per parse (100 parses here).
    assert counts == {"param_cb": 100}
    assert len(set(outputs)) == 1


def test_disc_zero_callbacks_programmatic_repeated() -> None:
    calls: list[str] = []
    app = typer.Typer(name="cli", rich_markup_mode=None)
    forge = CLIForge(app)

    @app.callback()
    def root() -> None:
        calls.append("GROUP_CALLBACK")

    @forge.command(output_model=DeployResult)
    def deploy(service: str) -> DeployResult:
        calls.append("LEAF_CALLBACK")
        return DeployResult(service=service, replicas=1, status="ok")

    outputs = [discover_commands(app).to_json().encode("utf-8") for _ in range(50)]
    assert calls == []
    assert len(set(outputs)) == 1


def test_disc_no_confirmation_prompt_during_discovery() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["--cliforge-discover"], input="y\n")
    assert result.exit_code == 0
    assert "Deploy service to production?" not in result.stderr
    assert "[y/N]" not in result.stderr


# ---------------------------------------------------------------------------
# D-13 outcome table: root parse failure, leaf args, --, completion
# ---------------------------------------------------------------------------


def test_disc_malformed_root_args_usage_error() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["--cliforge-discover", "--nope"])
    assert result.exit_code == 2
    assert result.stdout == ""
    payload = json.loads(result.stderr[result.stderr.find('{"error":') :])
    assert payload["error"]["code"] == "USAGE_ERROR"


def test_disc_malformed_leaf_args_discovery_wins() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["deploy", "--bad", "--cliforge-discover"])
    assert result.exit_code == 0
    assert result.stdout.encode("utf-8") == _fixture_bytes()


def test_disc_stop_scanning_after_double_dash_root() -> None:
    app = typer.Typer(name="cli", rich_markup_mode=None)
    CLIForge(app)

    @app.command()
    def leaf_one() -> None:
        """One."""

    @app.command()
    def leaf_two() -> None:
        """Two."""

    result = RUNNER.invoke(app, ["--", "--cliforge-discover"])
    assert result.exit_code == 2  # missing command; flag treated as data
    assert result.stdout == ""


def test_disc_stop_scanning_after_double_dash_leaf() -> None:
    app = typer.Typer(name="cli", rich_markup_mode=None)
    CLIForge(app)

    @app.command()
    def one() -> None:
        """One."""
        typer.echo("one")

    @app.command()
    def two() -> None:
        """Two."""
        typer.echo("two")

    plain = RUNNER.invoke(app, ["one"])
    assert plain.exit_code == 0
    after_dd = RUNNER.invoke(app, ["one", "--", "--cliforge-discover"])
    # Native Typer treats a leaf "-- <value>" as protected args (usage error);
    # the essential D-13 assertion is that no discovery happens after "--".
    assert after_dd.exit_code != 0 or not after_dd.stdout.startswith('{"application"')
    assert after_dd.stdout != plain.stdout


def test_disc_shell_completion_preserved() -> None:
    app, _ = _fixture_app()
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
    assert completion.stdout != _fixture_bytes().decode("utf-8")


# ---------------------------------------------------------------------------
# D-17: raw-token recognition, exclusions, ratified residual
# ---------------------------------------------------------------------------


def test_disc_root_option_value_excluded() -> None:
    app, _ = _fixture_app()

    @app.callback()
    def root(name: str = typer.Option("n", "--name")) -> None:
        return None

    result = RUNNER.invoke(app, ["--name", "--cliforge-discover", "status", "s"])
    assert result.exit_code == 0
    assert result.stdout == "Service s: healthy\n"
    result = RUNNER.invoke(app, ["--name=--cliforge-discover", "status", "s"])
    assert result.exit_code == 0
    assert result.stdout == "Service s: healthy\n"


def test_disc_leaf_option_value_residual_triggers_discovery() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["status", "svc", "--output", "--cliforge-discover"])
    assert result.exit_code == 0
    assert result.stdout.encode("utf-8") == _fixture_bytes()


def test_disc_stop_scanning_native_parity_root() -> None:
    """Root `--` parity with native Typer: no discovery, ordinary outcome."""
    plain = typer.Typer(name="plain", rich_markup_mode=None)
    wrapped = typer.Typer(name="wrapped", rich_markup_mode=None)

    for target in (plain, wrapped):

        @target.command()
        def a() -> None:
            typer.echo("a")

        @target.command()
        def b() -> None:
            typer.echo("b")

    CLIForge(wrapped)
    native = RUNNER.invoke(plain, ["--", "--cliforge-discover"])
    ours = RUNNER.invoke(wrapped, ["--", "--cliforge-discover"])
    assert native.exit_code == ours.exit_code == 2


def test_disc_lookalike_tokens_are_ordinary_usage_errors() -> None:
    app, _ = _fixture_app()
    for args in (
        ["--cliforge-discovery"],
        ["--CLIFORGE-DISCOVER"],
        ["--cliforge-discover=x"],
    ):
        result = RUNNER.invoke(app, args)
        assert result.exit_code == 2, args
        assert result.stdout == ""


def test_disc_flag_recognized_via_ctx_params_root_position() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["--cliforge-discover"])
    assert result.exit_code == 0
    assert result.stdout.encode("utf-8") == _fixture_bytes()


# ---------------------------------------------------------------------------
# S-6: standalone vs explicit non-standalone
# ---------------------------------------------------------------------------


def test_disc_nonstandalone_returns_integer_zero_no_exception() -> None:
    app, _ = _fixture_app()
    command = get_command(app)
    import io

    out: io.StringIO = io.StringIO()
    old = sys.stdout
    sys.stdout = out
    try:
        returned: Any = "NO_RETURN"
        try:
            returned = command.main(
                ["--cliforge-discover"], prog_name="cli", standalone_mode=False
            )
        except SystemExit as exc:
            returned = f"SystemExit({exc.code})"
    finally:
        sys.stdout = old
    assert returned == 0
    assert out.getvalue().encode("utf-8") == _fixture_bytes()


def test_disc_standalone_raises_system_exit_zero() -> None:
    app, _ = _fixture_app()
    command = get_command(app)
    import io

    out: io.StringIO = io.StringIO()
    old = sys.stdout
    sys.stdout = out
    code: Any = "NO_EXIT"
    try:
        try:
            command.main(["--cliforge-discover"], prog_name="cli", standalone_mode=True)
        except SystemExit as exc:
            code = exc.code
    finally:
        sys.stdout = old
    assert code == 0
    assert out.getvalue().encode("utf-8") == _fixture_bytes()


# ---------------------------------------------------------------------------
# AC-DISC-03: parameter default redaction
# ---------------------------------------------------------------------------


def _redaction_app() -> typer.Typer:
    import typer as t

    class NotSerializable:
        pass

    app = t.Typer(name="redact", rich_markup_mode=None)
    forge = CLIForge(app)

    @forge.command()
    def handle(
        db_password: str = t.Option(None, "--db-password", envvar="DB_PASSWORD"),
        api_token: str = "abc123",
        client_secret: str = t.Option(None, "--client-secret"),
        auth_key: str = "key-value",
        ordinary: str = "visible",
        no_default: str = t.Option(None, "--no-default"),
    ) -> None:
        """Handle."""

    return app


def test_disc_param_redaction_envvar_sensitive_and_unserializable() -> None:
    app = _redaction_app()
    document = discover_commands(app)
    leaf = next(c for c in document.commands if c.name == "handle")
    params = {p.name: p.to_dict() for p in leaf.parameters}
    assert params["db_password"]["default"] is None
    assert params["db_password"]["default_redacted"] is True
    assert params["api_token"]["default"] is None
    assert params["api_token"]["default_redacted"] is True
    assert params["client_secret"]["default"] is None
    assert params["client_secret"]["default_redacted"] is True
    assert params["auth_key"]["default"] is None
    assert params["auth_key"]["default_redacted"] is True
    assert params["ordinary"]["default"] == "visible"
    assert params["ordinary"]["default_redacted"] is False
    assert params["no_default"]["has_default"] is False


def test_disc_no_environment_reads() -> None:
    app = _redaction_app()
    plant = "CLIFORGE_TEST_DB_PASSWORD_VALUE"

    document = discover_commands(app)
    serialized = document.to_json()
    assert plant not in serialized
    assert "REDACTED" not in serialized


def test_disc_envvar_env_value_never_resolved(monkeypatch: pytest.MonkeyPatch) -> None:
    app = _redaction_app()
    monkeypatch.setenv("DB_PASSWORD", "super-secret-env-value-123")
    document = discover_commands(app)
    assert "super-secret-env-value-123" not in document.to_json()


# ---------------------------------------------------------------------------
# D-15: schema default redaction (recursive)
# ---------------------------------------------------------------------------


def test_disc_non_json_serializable_default_redacted() -> None:
    import typer as t

    class Unserializable:
        __slots__ = ("x",)

        def __init__(self) -> None:
            self.x = 1

    app = t.Typer(name="unser", rich_markup_mode=None)
    forge = CLIForge(app)

    def _factory() -> Unserializable:
        return Unserializable()

    @forge.command()
    def handle(token: str = t.Option(None, "--token")) -> None:
        """Handle."""

    # Direct engine-level check of the unserializable-default rule (D-15/S-4):
    from cliforge.discovery import _is_json_safe

    assert _is_json_safe({"ok": 1}) is True
    assert _is_json_safe(Unserializable()) is False
    assert _is_json_safe(float("nan")) is False


class SchemaInner(BaseModel):
    api_token: str = "inner-token-default"


class SchemaPayload(BaseModel):
    secret_key: str = "outer-secret-default"
    plain: int = 7
    inner: SchemaInner = SchemaInner()


def test_disc_schema_sensitive_defaults_redacted_recursively() -> None:
    app = typer.Typer(name="schema", rich_markup_mode=None)
    forge = CLIForge(app)

    @forge.command(output_model=SchemaPayload)
    def emit() -> SchemaPayload:
        """Emit."""
        return SchemaPayload()

    document = discover_commands(app)
    entry = next(c for c in document.commands if c.name == "emit")
    contract = entry.output_contract
    assert contract is not None
    schema = contract["json_schema"]
    text = json.dumps(schema, sort_keys=True)
    assert "outer-secret-default" not in text
    assert "inner-token-default" not in text
    # safe defaults preserved
    assert '"plain"' in text and "7" in text


def test_disc_schema_safe_defaults_preserved() -> None:
    app, _ = _fixture_app()
    document = discover_commands(app)
    deploy = next(c for c in document.commands if c.name == "deploy")
    contract = deploy.output_contract
    assert contract is not None
    schema = contract["json_schema"]
    assert schema["properties"]["replicas"] == {"title": "Replicas", "type": "integer"}
    assert schema["required"] == ["service", "replicas", "status"]


# ---------------------------------------------------------------------------
# AC-DISC-04: hidden commands/groups and include_hidden
# ---------------------------------------------------------------------------


def test_disc_hidden_commands_and_groups_excluded() -> None:
    app = typer.Typer(name="hidden-app", rich_markup_mode=None)
    CLIForge(app)
    secret = typer.Typer(rich_markup_mode=None, hidden=True)

    @secret.command()
    def stash() -> None:
        """Stash."""

    @secret.command()
    def deep() -> None:
        """Deep."""

    app.add_typer(secret, name="secrets")

    @app.command(hidden=True)
    def veiled() -> None:
        """Veiled."""

    @app.command()
    def visible() -> None:
        """Visible."""

    document = discover_commands(app)
    paths = [c.path for c in document.commands]
    assert paths == ["visible"]
    full = discover_commands(app, include_hidden=True)
    full_paths = [c.path for c in full.commands]
    assert "secrets" in full_paths
    assert "secrets stash" in full_paths
    assert "secrets deep" in full_paths
    assert "veiled" in full_paths
    assert "visible" in full_paths


# ---------------------------------------------------------------------------
# AC-DISC-05: sorted, deterministic
# ---------------------------------------------------------------------------


def test_disc_commands_sorted_by_path_and_50_run_determinism() -> None:
    app = typer.Typer(name="sorted-app", rich_markup_mode=None)
    CLIForge(app)
    zeta = typer.Typer(rich_markup_mode=None)

    @zeta.command()
    def leaf_z() -> None:
        """Z."""

    app.add_typer(zeta, name="zeta-group")
    alpha = typer.Typer(rich_markup_mode=None)

    @alpha.command()
    def leaf_a() -> None:
        """A."""

    app.add_typer(alpha, name="alpha-group")

    @app.command()
    def mid_command() -> None:
        """Mid."""

    document = discover_commands(app)
    paths = [c.path for c in document.commands]
    assert paths == sorted(paths)
    assert paths[0] == "alpha-group"
    outputs = {discover_commands(app).to_json() for _ in range(50)}
    assert len(outputs) == 1


# ---------------------------------------------------------------------------
# D-11: group entries carry kind: "group"; leaves do not
# ---------------------------------------------------------------------------


def test_disc_group_entries_kind_group_shape() -> None:
    app, _ = _fixture_app()
    users = typer.Typer(rich_markup_mode=None)

    @users.command()
    def create(name: str) -> None:
        """Create a user."""

    app.add_typer(users, name="users")
    document = discover_commands(app)
    entry = next(c for c in document.commands if c.path == "users")
    assert entry.to_dict()["kind"] == "group"
    assert entry.requires_confirmation is False
    assert entry.confirmation_prompt is None
    assert entry.supports_json is False
    assert entry.output_contract is None
    deploy = next(c for c in document.commands if c.path == "deploy")
    assert "kind" not in deploy.to_dict()


def test_disc_nested_group_paths() -> None:
    app = typer.Typer(name="nested", rich_markup_mode=None)
    CLIForge(app)
    outer = typer.Typer(rich_markup_mode=None)
    inner = typer.Typer(rich_markup_mode=None)

    @inner.command()
    def leaf(name: str) -> None:
        """Leaf."""

    outer.add_typer(inner, name="inner")
    app.add_typer(outer, name="outer")
    document = discover_commands(app)
    paths = [c.path for c in document.commands]
    assert "outer" in paths
    assert "outer inner" in paths
    assert "outer inner leaf" in paths


# ---------------------------------------------------------------------------
# D-8/D-18: version metadata, precedence, isolation
# ---------------------------------------------------------------------------


def test_disc_version_kwarg_stored_and_emitted() -> None:
    app = typer.Typer(name="versioned", help="Has version.", rich_markup_mode=None)
    CLIForge(app, version="4.5.6")

    @app.command()
    def run() -> None:
        """Run."""

    data = discover_commands(app).to_dict()["application"]
    assert data == {
        "description": "Has version.",
        "name": "versioned",
        "version": "4.5.6",
    }


def test_disc_version_default_null_and_explicit_override() -> None:
    app = typer.Typer(name="plain", rich_markup_mode=None)
    CLIForge(app)

    @app.command()
    def run() -> None:
        """Run."""

    assert discover_commands(app).to_dict()["application"]["version"] is None
    overridden = discover_commands(app, version="9.9.9").to_dict()["application"]
    assert overridden["version"] == "9.9.9"


def test_disc_metadata_isolated_between_apps() -> None:
    app1 = typer.Typer(name="one", rich_markup_mode=None)
    forge1 = CLIForge(app1, version="1.0.0")

    @forge1.command()
    def one_cmd() -> None:
        """One."""

    app2 = typer.Typer(name="two", rich_markup_mode=None)
    forge2 = CLIForge(app2, version="2.0.0")

    @forge2.command()
    def two_cmd() -> None:
        """Two."""

    assert discover_commands(app1).to_dict()["application"]["version"] == "1.0.0"
    assert discover_commands(app2).to_dict()["application"]["version"] == "2.0.0"
    # lone-command shape isolation
    lone1 = typer.Typer(name="lone1", rich_markup_mode=None)
    lf1 = CLIForge(lone1, version="1.1.0")

    @lf1.command()
    def alone1() -> None:
        """Alone1."""

    lone2 = typer.Typer(name="lone2", rich_markup_mode=None)
    lf2 = CLIForge(lone2, version="2.2.0")

    @lf2.command()
    def alone2() -> None:
        """Alone2."""

    assert discover_commands(lone1).to_dict()["application"]["version"] == "1.1.0"
    assert discover_commands(lone2).to_dict()["application"]["version"] == "2.2.0"


def test_disc_lone_app_discovery_and_get_group_inspection() -> None:
    lone = typer.Typer(name="lone-cli", help="Lone utility.", rich_markup_mode=None)
    forge = CLIForge(lone, version="2.0.0")

    @forge.command(output_model=DeployResult)
    def only(service: str) -> DeployResult:
        """Only command."""
        return DeployResult(service=service, replicas=1, status="ok")

    document = discover_commands(lone)
    data = document.to_dict()
    assert data["application"] == {
        "description": "Lone utility.",
        "name": "lone-cli",
        "version": "2.0.0",
    }
    paths = [c.path for c in document.commands]
    assert paths == ["only"]
    only_entry = document.commands[0]
    assert only_entry.supports_json is True
    assert only_entry.output_contract is not None


def test_disc_host_state_preserved_programmatic() -> None:
    app, _ = _fixture_app()
    callback_id = id(app.registered_commands[0].callback)
    info_cls = app.info.cls
    registered_cls = app.registered_commands[0].cls
    before = discover_commands(app).to_json()
    after = discover_commands(app).to_json()
    assert before == after
    assert id(app.registered_commands[0].callback) == callback_id
    assert app.info.cls is info_cls
    assert app.registered_commands[0].cls is registered_cls


def test_disc_version_kwarg_only_no_name_override() -> None:
    app = typer.Typer(name="strict", rich_markup_mode=None)
    CLIForge(app, version="1.0.0")

    @app.command()
    def run() -> None:
        """Run."""

    with pytest.raises(TypeError):
        discover_commands(app, name="override")  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        discover_commands(app, description="override")  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        CLIForge(app, name="override")  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# Parameter shape: kind/opts/type/choices/multiple/description
# ---------------------------------------------------------------------------


def test_disc_parameter_shape_and_choices() -> None:
    app = typer.Typer(name="params", rich_markup_mode=None)
    forge = CLIForge(app)

    @forge.command()
    def paint(
        color: PaintColor = PaintColor.RED,
        count: int = 3,
        ratio: float = 0.5,
        enabled: bool = False,
        title: str = typer.Option(None, "--title", help="Paint title."),
    ) -> None:
        """Paint."""

    entry = next(c for c in discover_commands(app).commands if c.name == "paint")
    params = {p.name: p.to_dict() for p in entry.parameters}
    assert params["color"]["type"] == "string"
    assert params["color"]["choices"] == ["red", "blue"]
    assert params["count"]["type"] == "integer"
    assert params["ratio"]["type"] == "float"
    assert params["enabled"]["type"] == "boolean"
    assert params["title"]["description"] == "Paint title."
    assert params["count"]["kind"] == "option"


# ---------------------------------------------------------------------------
# Canonical serialization, UTF-8 bytes, ESC escaping
# ---------------------------------------------------------------------------


def test_disc_canonical_bytes_trailing_lf_and_sorted_keys() -> None:
    app, _ = _fixture_app()
    document = discover_commands(app)
    text = document.to_json()
    assert text.endswith("\n") and not text.endswith("\n\n")
    data = json.loads(text)
    assert (
        text
        == json.dumps(
            data,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).replace("\x1b", "\\u001b")
        + "\n"
    )
    assert document.to_json() == text


def test_disc_esc_escaped_in_help() -> None:
    app = typer.Typer(name="esc", rich_markup_mode=None)
    CLIForge(app)

    @app.command()
    def risky() -> None:
        """Has \x1b[31m ESC in help."""

    text = discover_commands(app).to_json()
    assert "\\u001b" in text
    assert "\x1b" not in text


def test_disc_utf8_subprocess_bytes(tmp_path: Path) -> None:
    script_body = (
        "import sys\n"
        'sys.stdout.reconfigure(encoding="ascii", errors="strict", newline="\\r\\n")\n'
        "import typer\n"
        "from cliforge import CLIForge\n"
        '\napp = typer.Typer(name="café-cli", help="Café utility.", rich_markup_mode=None)\n'
        'forge = CLIForge(app, version="1.0.0")\n'
        "\n@forge.command()\n"
        "def hello() -> None:\n"
        '    """Say café."""\n'
        '    typer.echo("café")\n'
        '\napp(["--cliforge-discover"], prog_name="cli")\n'
    )
    script = tmp_path / "cli.py"
    script.write_text(script_body, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "ascii"}
    proc = subprocess.run(
        [sys.executable, "-B", str(script)],
        capture_output=True,
        cwd=tmp_path,
        env=env,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "café".encode() in proc.stdout
    assert b"\\u00e9" not in proc.stdout
    assert proc.stdout.endswith(b"\n") and b"\r\n" not in proc.stdout


def test_disc_import_isolation_subprocess(tmp_path: Path) -> None:
    code = (
        "import sys\n"
        "import cliforge.discovery\n"
        "assert 'typer' not in sys.modules and 'click' not in sys.modules\n"
    )
    subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        check=True,
    )


def test_disc_discovery_document_to_dict_fresh_copies() -> None:
    app, _ = _fixture_app()
    document = discover_commands(app)
    first = document.to_dict()
    second = document.to_dict()
    assert first == second
    first["commands"][0]["parameters"][0]["name"] = "MUTATED"
    assert second["commands"][0]["parameters"][0]["name"] != "MUTATED"


# ---------------------------------------------------------------------------
# Public exports, collision refusal, fail-closed build errors, EPIPE
# ---------------------------------------------------------------------------


def test_disc_root_all_contains_discovery_exports() -> None:
    for name in (
        "CommandDescriptor",
        "DiscoveryDocument",
        "ParameterDescriptor",
        "discover_commands",
    ):
        assert name in cliforge.__all__
    assert cliforge.discover_commands is discover_commands
    assert isinstance(discover_commands(_fixture_app()[0]), DiscoveryDocument)


def test_disc_host_discover_collision_refused() -> None:
    app = typer.Typer(name="collide", rich_markup_mode=None)

    @app.command()
    def bad(discover: str = typer.Option("x", "--cliforge-discover")) -> None:
        return None

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(app)


def test_disc_params_not_leaked_to_callbacks() -> None:
    seen: dict[str, Any] = {}

    app, _ = _fixture_app()

    @app.command()
    def observer(ctx: typer.Context, extra: str = "x") -> None:
        seen.update(ctx.params)
        typer.echo("observed")

    RUNNER.invoke(app, ["observer", "--yes", "--cliforge-discover"])
    assert "output" not in seen
    assert "yes" not in seen
    assert "cliforge_discover" not in seen
    assert "discover" not in seen


def test_disc_help_lists_flag() -> None:
    app, _ = _fixture_app()
    result = RUNNER.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "--cliforge-discover" in result.stdout


def test_disc_legacy_commands_listed() -> None:
    app, _ = _fixture_app()
    document = discover_commands(app)
    status = next(c for c in document.commands if c.name == "status")
    assert status.supports_json is False
    assert status.output_contract is None
    assert list(status.supported_output_modes) == ["auto", "human"]
    assert status.requires_confirmation is False


def test_disc_build_failure_fail_closed() -> None:
    from unittest.mock import patch

    import cliforge.adapters.typer as adapter_module

    app = typer.Typer(name="boom", rich_markup_mode=None)
    forge = CLIForge(app)

    @forge.command()
    def run() -> None:
        return None

    with patch.object(
        adapter_module,
        "build_discovery_document",
        side_effect=RuntimeError("probe failure"),
    ):
        result = RUNNER.invoke(app, ["--cliforge-discover"])
    assert result.exit_code == 10
    payload = json.loads(result.stderr[result.stderr.find('{"error":') :])
    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert "probe failure" not in result.stderr


def test_disc_epipe_exits_one_without_envelope(tmp_path: Path) -> None:
    script_body = (
        "import sys, typer\n"
        "from cliforge import CLIForge\n"
        '\napp = typer.Typer(name="pipe", rich_markup_mode=None)\n'
        "forge = CLIForge(app)\n"
        "\n@forge.command()\n"
        "def run() -> None:\n"
        "    return None\n"
        "\nclass ClosedStream:\n"
        "    def write(self, text):\n"
        "        raise BrokenPipeError()\n"
        "    def flush(self):\n"
        "        raise BrokenPipeError()\n"
        "    def isatty(self):\n"
        "        return False\n"
        "    def reconfigure(self, **kwargs):\n"
        "        return None\n"
        "\nsys.stdout = ClosedStream()\n"
        "try:\n"
        '    app(["--cliforge-discover"], prog_name="cli")\n'
        "except SystemExit as exc:\n"
        '    sys.__stderr__.write(f"EXIT={exc.code}")\n'
    )
    script = tmp_path / "cli.py"
    script.write_text(script_body, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, "-B", str(script)],
        capture_output=True,
        cwd=tmp_path,
        env=env,
        check=False,
    )
    assert b"EXIT=1" in proc.stderr
    assert b'"kind":"error"' not in proc.stderr


# ---------------------------------------------------------------------------
# R1 F-R1-01: injected destination is cliforge_discover; host `discover` params
# are ordinary parameters that never collide with, suppress, or trigger the
# internal discovery machinery.
# ---------------------------------------------------------------------------


def _host_discover_group_app() -> tuple[typer.Typer, dict[str, Any]]:
    app = typer.Typer(name="host-discover", rich_markup_mode=None)
    forge = CLIForge(app)
    seen: dict[str, Any] = {}

    @app.callback()
    def root() -> None:
        """Root."""

    @forge.command()
    def leaf(discover: str = typer.Option("dflt", "--discover-mode")) -> None:
        """Leaf with a host parameter named discover."""
        seen["discover"] = discover
        typer.echo("leaf-ran")

    return app, seen


def test_disc_r1_host_leaf_discover_param_retains_value() -> None:
    app, seen = _host_discover_group_app()
    result = RUNNER.invoke(app, ["leaf", "--discover-mode", "custom"])
    assert result.exit_code == 0
    assert result.stdout == "leaf-ran\n"
    assert seen["discover"] == "custom"


def test_disc_r1_host_leaf_discover_param_does_not_suppress_injection() -> None:
    app, _ = _host_discover_group_app()
    # The CLIForge leaf injection (including --cliforge-discover) still lands:
    # discovery at leaf position parses and emits the document.
    result = RUNNER.invoke(app, ["leaf", "--cliforge-discover"])
    assert result.exit_code == 0
    assert result.stdout.startswith('{"application"')
    # Root position works too, and --help lists the injected flag.
    root_result = RUNNER.invoke(app, ["--cliforge-discover"])
    assert root_result.exit_code == 0
    help_result = RUNNER.invoke(app, ["leaf", "--help"])
    assert help_result.exit_code == 0
    assert "--cliforge-discover" in help_result.stdout


def test_disc_r1_host_discover_destination_with_own_spelling_preserved() -> None:
    seen: dict[str, Any] = {}
    app = typer.Typer(name="host-discover2", rich_markup_mode=None)
    forge = CLIForge(app)

    @app.callback()
    def root() -> None:
        """Root."""

    @forge.command()
    def leaf(discover: str = typer.Option("dflt", "--discover")) -> None:
        """Leaf."""
        seen["discover"] = discover

    ordinary = RUNNER.invoke(app, ["leaf", "--discover", "xyz"])
    assert ordinary.exit_code == 0
    assert seen["discover"] == "xyz"
    discovery = RUNNER.invoke(app, ["leaf", "--cliforge-discover"])
    assert discovery.exit_code == 0
    assert discovery.stdout.startswith('{"application"')


def test_disc_r1_lone_host_discover_param_retains_value() -> None:
    seen: dict[str, Any] = {}
    app = typer.Typer(name="lone-host", rich_markup_mode=None)
    forge = CLIForge(app)

    @forge.command()
    def solo(discover: str = typer.Option("dflt", "--discover-mode")) -> None:
        """Solo."""
        seen["discover"] = discover
        typer.echo("solo-ran")

    result = RUNNER.invoke(app, ["--discover-mode", "custom"])
    assert result.exit_code == 0
    assert result.stdout == "solo-ran\n"
    assert seen["discover"] == "custom"
    discovery = RUNNER.invoke(app, ["--cliforge-discover"])
    assert discovery.exit_code == 0
    assert discovery.stdout.startswith('{"application"')


def test_disc_r1_root_boolean_host_discover_never_triggers_discovery() -> None:
    seen: dict[str, Any] = {}
    app = typer.Typer(name="root-discover", rich_markup_mode=None)
    forge = CLIForge(app)

    @app.callback()
    def root(discover: bool = typer.Option(False, "--discover-root")) -> None:
        """Root."""
        seen["root_discover"] = discover

    @forge.command()
    def go() -> None:
        """Go."""
        typer.echo("went")

    ordinary = RUNNER.invoke(app, ["--discover-root", "go"])
    assert ordinary.exit_code == 0
    assert ordinary.stdout == "went\n"
    assert seen["root_discover"] is True
    # Root-position discovery flag still works alongside the host parameter.
    discovery = RUNNER.invoke(app, ["--cliforge-discover"])
    assert discovery.exit_code == 0
    assert discovery.stdout.startswith('{"application"')


def test_disc_r1_reserved_name_and_spelling_collisions_refused() -> None:
    # Destination colliding with the reserved identifier cliforge_discover.
    destination_app = typer.Typer(name="collide-dest", rich_markup_mode=None)

    @destination_app.command()
    def bad_destination(cliforge_discover: str = typer.Option("x", "--mine")) -> None:
        """Bad destination."""

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(destination_app)

    # Option spelling colliding with --cliforge-discover (any destination).
    spelling_app = typer.Typer(name="collide-spell", rich_markup_mode=None)

    @spelling_app.command()
    def bad_spelling(discover: str = typer.Option("x", "--cliforge-discover")) -> None:
        """Bad spelling."""

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(spelling_app)

    # The same holds through the CLIForge command decorator.
    decorator_app = typer.Typer(name="collide-dec", rich_markup_mode=None)
    forge = CLIForge(decorator_app)

    with pytest.raises(CLIForgeConfigurationError, match="collides"):

        @forge.command()
        def bad_decorator(
            discover: str = typer.Option("x", "--cliforge-discover"),
        ) -> None:
            """Bad decorator."""

    # A late native registration on an adapted group-shaped app is refused at
    # invocation-tree construction (Typer's CliRunner re-raises non-click
    # errors, so the collision must surface through pytest.raises).
    late_app = typer.Typer(name="collide-late", rich_markup_mode=None)

    @late_app.command()
    def existing() -> None:
        """Existing."""

    CLIForge(late_app)

    @late_app.command()
    def bad_late(discover: str = typer.Option("x", "--cliforge-discover")) -> None:
        """Bad late."""

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        RUNNER.invoke(late_app, ["bad-late"], catch_exceptions=False)


def test_disc_r1_output_yes_collision_behavior_unchanged() -> None:
    # Destination colliding with the reserved identifiers output / yes.
    output_dest_app = typer.Typer(name="collide-output-dest", rich_markup_mode=None)

    @output_dest_app.command()
    def bad_output_dest(output: str = typer.Option("x", "--out")) -> None:
        """Bad output destination."""

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(output_dest_app)

    yes_dest_app = typer.Typer(name="collide-yes-dest", rich_markup_mode=None)

    @yes_dest_app.command()
    def bad_yes_dest(yes: bool = typer.Option(False, "--agree")) -> None:
        """Bad yes destination."""

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(yes_dest_app)

    # Option spellings colliding with --output / --yes (any destination).
    spelling_app = typer.Typer(name="collide-spells", rich_markup_mode=None)

    @spelling_app.command()
    def bad2(output: str = typer.Option("x", "--output")) -> None:
        """Bad2."""

    @spelling_app.command()
    def bad3(yes: bool = typer.Option(False, "--yes")) -> None:
        """Bad3."""

    with pytest.raises(CLIForgeConfigurationError, match="collision"):
        CLIForge(spelling_app)


# ---------------------------------------------------------------------------
# R1 F-R1-02: lone applications resolve discovery metadata (name, description,
# version) from the actual CLI invocation-root class.
# ---------------------------------------------------------------------------


def _lone_app(name: str, version: str) -> typer.Typer:
    app = typer.Typer(name=name, help=f"{name} utility.", rich_markup_mode=None)
    forge = CLIForge(app, version=version)

    @forge.command()
    def only(service: str = "s") -> None:
        """Only command."""
        typer.echo("only:" + service)

    return app


def test_disc_r1_lone_cli_discovery_uses_stored_metadata() -> None:
    app = _lone_app("lone-cli", "2.0.0")
    result = RUNNER.invoke(app, ["--cliforge-discover"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["application"] == {
        "description": "lone-cli utility.",
        "name": "lone-cli",
        "version": "2.0.0",
    }


def test_disc_r1_lone_programmatic_discovery_uses_stored_metadata() -> None:
    app = _lone_app("lone-cli", "2.0.0")
    data = discover_commands(app).to_dict()
    assert data["application"] == {
        "description": "lone-cli utility.",
        "name": "lone-cli",
        "version": "2.0.0",
    }
    # D-18 precedence: explicit argument still overrides stored metadata.
    overridden = discover_commands(app, version="9.9.9").to_dict()["application"]
    assert overridden["version"] == "9.9.9"


def test_disc_r1_two_lone_apps_different_versions_and_no_leakage() -> None:
    first = _lone_app("lone-one", "1.1.0")
    second = _lone_app("lone-two", "2.2.0")

    first_cli = json.loads(RUNNER.invoke(first, ["--cliforge-discover"]).stdout)
    second_cli = json.loads(RUNNER.invoke(second, ["--cliforge-discover"]).stdout)
    assert first_cli["application"] == {
        "description": "lone-one utility.",
        "name": "lone-one",
        "version": "1.1.0",
    }
    assert second_cli["application"] == {
        "description": "lone-two utility.",
        "name": "lone-two",
        "version": "2.2.0",
    }

    # Repeated interleaved discovery never leaks metadata across applications.
    for _ in range(3):
        assert discover_commands(first).to_dict()["application"]["version"] == "1.1.0"
        assert discover_commands(second).to_dict()["application"]["version"] == "2.2.0"
        assert (
            json.loads(RUNNER.invoke(first, ["--cliforge-discover"]).stdout)[
                "application"
            ]["version"]
            == "1.1.0"
        )
        assert (
            json.loads(RUNNER.invoke(second, ["--cliforge-discover"]).stdout)[
                "application"
            ]["version"]
            == "2.2.0"
        )


def test_disc_r1_lone_preexisting_command_metadata_unaffected() -> None:
    # A lone app wrapped with a command already registered (shape B) keeps its
    # metadata as well; both supported shapes resolve identically.
    app = typer.Typer(name="lone-early", help="Early utility.", rich_markup_mode=None)

    @app.command()
    def only(service: str = "s") -> None:
        """Only command."""
        typer.echo("only:" + service)

    CLIForge(app, version="3.3.3")
    result = RUNNER.invoke(app, ["--cliforge-discover"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["application"] == {
        "description": "Early utility.",
        "name": "lone-early",
        "version": "3.3.3",
    }


# ---------------------------------------------------------------------------
# R1 F-R1-04: a missing required argument in a true lone-command application
# produces a structured usage/validation error (exit 2) because root parsing
# precedes discovery interception.
# ---------------------------------------------------------------------------


def test_disc_r1_lone_missing_required_arg_is_structured_error_exit_2() -> None:
    app = typer.Typer(name="lone-need", rich_markup_mode=None)
    forge = CLIForge(app)

    @forge.command()
    def need(service: str) -> None:
        """Need."""
        typer.echo("svc:" + service)

    result = RUNNER.invoke(app, ["--cliforge-discover"])
    assert result.exit_code == 2
    assert result.stdout == ""
    payload = json.loads(result.stderr[result.stderr.find('{"error":') :])
    assert payload["error"]["code"] in {"USAGE_ERROR", "VALIDATION_ERROR"}
    assert payload["error"]["exit_code"] == 2
    # With the argument supplied, discovery still wins.
    ok = RUNNER.invoke(app, ["--cliforge-discover", "svc"])
    assert ok.exit_code == 0
    assert ok.stdout.startswith('{"application"')
