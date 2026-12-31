"""Output contract, canonical serialization, and stream-boundary tests."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import FrozenInstanceError, is_dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal
from enum import Enum, IntEnum, StrEnum
from pathlib import Path
from typing import Any, Literal, cast
from uuid import UUID

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

import cliforge.output as output_module
from cliforge.core import ResolvedFormat, StreamSet
from cliforge.output import (
    HumanRenderer,
    OutputContract,
    OutputSerializationError,
    OutputValidationError,
    render_command_output,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "result_deploy.golden.json"


class DeployResult(BaseModel):
    service: str
    replicas: int
    status: str


class ChildResult(BaseModel):
    label: str
    count: int


class OrdinaryEnum(Enum):
    READY = "ready"


class TextEnum(StrEnum):
    ACTIVE = "active"


class NumberEnum(IntEnum):
    PRIMARY = 7


class ComplexResult(BaseModel):
    amount: Decimal
    occurred_at: datetime
    day: date
    moment: time
    identifier: UUID
    state: OrdinaryEnum
    text_state: TextEnum
    number_state: NumberEnum
    missing: str | None
    nested: ChildResult


class NonObjectResult(BaseModel):
    def model_dump(
        self,
        *,
        mode: Literal["json", "python"] | str = "python",
        include: Any = None,
        exclude: Any = None,
        context: Any = None,
        by_alias: bool | None = None,
        exclude_unset: bool = False,
        exclude_defaults: bool = False,
        exclude_none: bool = False,
        exclude_computed_fields: bool = False,
        round_trip: bool = False,
        warnings: Literal["none", "warn", "error"] | bool = True,
        fallback: Any = None,
        serialize_as_any: bool = False,
        polymorphic_serialization: bool | None = None,
    ) -> Any:
        return "not an object"


class MetricResult(BaseModel):
    value: float


class NestedMetricResult(BaseModel):
    nested: MetricResult


class OtherResult(BaseModel):
    unrelated: str


class MessageResult(BaseModel):
    message: str
    nested: ChildResult | None = None


class _OutputStream:
    def __init__(self) -> None:
        self.buffer = io.StringIO()
        self.write_calls: list[str] = []
        self.flush_calls = 0
        self.closed = False

    def write(self, payload: str) -> int:
        self.write_calls.append(payload)
        return self.buffer.write(payload)

    def flush(self) -> None:
        self.flush_calls += 1

    def close(self) -> None:
        self.closed = True

    @property
    def text(self) -> str:
        return self.buffer.getvalue()


class _FailingStream(_OutputStream):
    def __init__(self, error: Exception, *, fail_on_flush: bool = False) -> None:
        super().__init__()
        self.error = error
        self.fail_on_flush = fail_on_flush

    def write(self, payload: str) -> int:
        if not self.fail_on_flush:
            self.write_calls.append(payload)
            raise self.error
        return super().write(payload)

    def flush(self) -> None:
        self.flush_calls += 1
        if self.fail_on_flush:
            raise self.error


def _streams(stdout: object | None = None) -> StreamSet:
    return StreamSet(
        stdin=cast(Any, io.StringIO()),
        stdout=cast(Any, _OutputStream() if stdout is None else stdout),
        stderr=cast(Any, io.StringIO()),
    )


def _render_json(
    value: object,
    *,
    contract: OutputContract[Any] | None = None,
    command: str = "deploy",
    streams: StreamSet | None = None,
) -> None:
    render_command_output(
        value,
        output_contract=contract or OutputContract(output_model=DeployResult),
        command=command,
        output_format=ResolvedFormat.JSON,
        streams=streams or _streams(),
    )


def _complex_result() -> ComplexResult:
    return ComplexResult(
        amount=Decimal("19.9500"),
        occurred_at=datetime(2026, 12, 7, 22, 45, tzinfo=UTC),
        day=date(2026, 12, 7),
        moment=time(22, 45, 1, 250000),
        identifier=UUID("550e8400-e29b-41d4-a716-446655440000"),
        state=OrdinaryEnum.READY,
        text_state=TextEnum.ACTIVE,
        number_state=NumberEnum.PRIMARY,
        missing=None,
        nested=ChildResult(label="child", count=2),
    )


def test_contract_construction_and_validation() -> None:
    assert output_module.__all__ == [
        "HumanRenderer",
        "OutputContract",
        "OutputSerializationError",
        "OutputValidationError",
        "render_command_output",
    ]
    contract = OutputContract(output_model=DeployResult)
    assert contract.output_model is DeployResult
    assert contract.human_renderer is None
    assert is_dataclass(contract)
    assert contract.validate({"service": "api", "replicas": 2, "status": "ok"}) == (
        DeployResult(service="api", replicas=2, status="ok")
    )
    model = DeployResult(service="api", replicas=2, status="ok")
    assert contract.validate(model) is model
    with pytest.raises(FrozenInstanceError):
        cast(Any, contract).output_model = OtherResult
    with pytest.raises(TypeError):
        cast(Any, OutputContract)(DeployResult)

    for invalid_model in (model, dict, object, None, "DeployResult"):
        with pytest.raises(TypeError):
            OutputContract(output_model=cast(Any, invalid_model))
    with pytest.raises(TypeError):
        OutputContract(output_model=DeployResult, human_renderer=cast(Any, "render"))


def test_golden_fixture_is_byte_exact() -> None:
    stdout = _OutputStream()
    _render_json(
        DeployResult(service="billing-api", replicas=3, status="deployed"),
        streams=_streams(stdout),
    )
    actual = stdout.text.encode("utf-8")
    expected = FIXTURE.read_bytes()
    assert actual == expected
    assert actual.endswith(b"\n")
    assert not actual.endswith(b"\n\n")
    assert actual.count(b"\n") == 1
    assert b": " not in actual
    assert b", " not in actual
    assert stdout.write_calls == [expected.decode("utf-8")]
    assert stdout.flush_calls == 1
    assert stdout.closed is False
    document = json.loads(actual)
    assert list(document) == ["command", "data", "kind", "ok", "protocol_version"]
    assert document == {
        "protocol_version": "1.0",
        "kind": "result",
        "ok": True,
        "command": "deploy",
        "data": {"service": "billing-api", "replicas": 3, "status": "deployed"},
    }


def test_hundred_serializations_are_deterministic() -> None:
    outputs: list[bytes] = []
    for _ in range(100):
        stdout = _OutputStream()
        _render_json(
            DeployResult(service="billing-api", replicas=3, status="deployed"),
            streams=_streams(stdout),
        )
        outputs.append(stdout.text.encode("utf-8"))
    assert len(set(outputs)) == 1


def test_complex_pydantic_types_use_json_mode() -> None:
    stdout = _OutputStream()
    _render_json(
        _complex_result(),
        contract=OutputContract(output_model=ComplexResult),
        streams=_streams(stdout),
    )
    data = json.loads(stdout.text)["data"]
    assert data == {
        "amount": "19.9500",
        "occurred_at": "2026-12-07T22:45:00Z",
        "day": "2026-12-07",
        "moment": "22:45:01.250000",
        "identifier": "550e8400-e29b-41d4-a716-446655440000",
        "state": "ready",
        "text_state": "active",
        "number_state": 7,
        "missing": None,
        "nested": {"label": "child", "count": 2},
    }
    first = stdout.text
    second = _OutputStream()
    _render_json(
        _complex_result(),
        contract=OutputContract(output_model=ComplexResult),
        streams=_streams(second),
    )
    assert second.text == first


@pytest.mark.parametrize("nested", [False, True])
def test_ascii_esc_is_escaped_without_losing_content(nested: bool) -> None:
    message = "\x1b[31mred\x1b[0m café"
    value = MessageResult(
        message="unchanged",
        nested=ChildResult(label=message, count=1) if nested else None,
    )
    if not nested:
        value.message = message
    stdout = _OutputStream()
    _render_json(
        value,
        contract=OutputContract(output_model=MessageResult),
        streams=_streams(stdout),
    )
    encoded = stdout.text.encode("utf-8")
    assert b"\x1b" not in encoded
    assert encoded.count(b"\\u001b") == 2
    assert "café".encode() in encoded
    data = json.loads(encoded)["data"]
    recovered = data["nested"]["label"] if nested else data["message"]
    assert recovered == message


@pytest.mark.parametrize(
    "value",
    [
        {"service": "api", "status": "ok"},
        {"service": "api", "replicas": object(), "status": "ok"},
        "not a result",
        42,
        OtherResult(unrelated="not deployment data"),
    ],
)
def test_validation_failures_are_atomic(value: object) -> None:
    stdout = _OutputStream()
    with pytest.raises(OutputValidationError) as caught:
        _render_json(value, streams=_streams(stdout))
    assert caught.value.exit_code == 5
    assert isinstance(caught.value.__cause__, ValidationError)
    assert stdout.text == ""
    assert stdout.write_calls == []
    assert stdout.flush_calls == 0


@pytest.mark.parametrize("number", [float("nan"), float("inf"), float("-inf")])
@pytest.mark.parametrize("nested", [False, True])
def test_non_finite_float_serialization_failures_are_atomic(
    number: float,
    nested: bool,
) -> None:
    value: BaseModel
    contract: OutputContract[Any]
    if nested:
        value = NestedMetricResult(nested=MetricResult(value=number))
        contract = OutputContract(output_model=NestedMetricResult)
    else:
        value = MetricResult(value=number)
        contract = OutputContract(output_model=MetricResult)
    stdout = _OutputStream()
    with pytest.raises(OutputSerializationError) as caught:
        _render_json(value, contract=contract, streams=_streams(stdout))
    assert caught.value.exit_code == 5
    assert isinstance(caught.value.__cause__, ValueError)
    assert stdout.text == ""
    assert stdout.write_calls == []
    assert stdout.flush_calls == 0


def test_non_object_model_dump_is_serialization_error_without_output() -> None:
    stdout = _OutputStream()
    with pytest.raises(OutputSerializationError) as caught:
        _render_json(
            NonObjectResult(),
            contract=OutputContract(output_model=NonObjectResult),
            streams=_streams(stdout),
        )
    assert caught.value.exit_code == 5
    assert isinstance(caught.value.__cause__, TypeError)
    assert stdout.text == ""
    assert stdout.write_calls == []


def test_default_human_non_finite_value_fails_before_output() -> None:
    stdout = _OutputStream()
    with pytest.raises(OutputSerializationError) as caught:
        render_command_output(
            MetricResult(value=float("nan")),
            output_contract=OutputContract(output_model=MetricResult),
            command="metric",
            output_format=ResolvedFormat.HUMAN,
            streams=_streams(stdout),
        )
    assert caught.value.exit_code == 5
    assert isinstance(caught.value.__cause__, ValueError)
    assert stdout.text == ""
    assert stdout.write_calls == []


def test_default_human_renderer_is_deterministic_and_includes_nested_null() -> None:
    renderer = HumanRenderer()
    first = renderer(_complex_result())
    assert first == (
        "amount: 19.9500\n"
        "day: 2026-12-07\n"
        "identifier: 550e8400-e29b-41d4-a716-446655440000\n"
        "missing: null\n"
        "moment: 22:45:01.250000\n"
        'nested: {"count":2,"label":"child"}\n'
        "number_state: 7\n"
        "occurred_at: 2026-12-07T22:45:00Z\n"
        "state: ready\n"
        "text_state: active\n"
    )
    assert renderer(_complex_result()) == first
    assert first.endswith("\n")
    assert "protocol_version" not in first
    assert '"kind":"result"' not in first

    stdout = _OutputStream()
    render_command_output(
        _complex_result(),
        output_contract=OutputContract(output_model=ComplexResult),
        command="complex",
        output_format=ResolvedFormat.HUMAN,
        streams=_streams(stdout),
    )
    assert stdout.text == first
    assert stdout.write_calls == [first]
    assert stdout.flush_calls == 1


def test_custom_renderer_receives_validated_model_once() -> None:
    received: list[DeployResult] = []

    def render(model: DeployResult) -> str:
        received.append(model)
        return f"Deployed {model.service} with {model.replicas} replicas.\n"

    stdout = _OutputStream()
    render_command_output(
        {"service": "api", "replicas": "3", "status": "deployed"},
        output_contract=OutputContract(
            output_model=DeployResult,
            human_renderer=render,
        ),
        command="deploy",
        output_format=ResolvedFormat.HUMAN,
        streams=_streams(stdout),
    )
    assert received == [DeployResult(service="api", replicas=3, status="deployed")]
    assert stdout.text == "Deployed api with 3 replicas.\n"
    assert "protocol_version" not in stdout.text
    assert stdout.write_calls == [stdout.text]


def test_custom_renderer_failure_writes_nothing() -> None:
    calls = 0

    def fail(model: DeployResult) -> str:
        nonlocal calls
        calls += 1
        assert isinstance(model, DeployResult)
        raise RuntimeError("renderer failed after preparing a prefix")

    stdout = _OutputStream()
    with pytest.raises(RuntimeError, match="renderer failed"):
        render_command_output(
            DeployResult(service="api", replicas=3, status="deployed"),
            output_contract=OutputContract(
                output_model=DeployResult,
                human_renderer=fail,
            ),
            command="deploy",
            output_format=ResolvedFormat.HUMAN,
            streams=_streams(stdout),
        )
    assert calls == 1
    assert stdout.text == ""
    assert stdout.write_calls == []
    assert stdout.flush_calls == 0


def test_custom_renderer_must_return_text_without_output() -> None:
    stdout = _OutputStream()
    with pytest.raises(TypeError, match="must return str"):
        render_command_output(
            DeployResult(service="api", replicas=3, status="deployed"),
            output_contract=OutputContract(
                output_model=DeployResult,
                human_renderer=cast(Any, lambda model: model.model_dump()),
            ),
            command="deploy",
            output_format=ResolvedFormat.HUMAN,
            streams=_streams(stdout),
        )
    assert stdout.text == ""
    assert stdout.write_calls == []


@pytest.mark.parametrize("format", [ResolvedFormat.HUMAN, ResolvedFormat.JSON])
@pytest.mark.parametrize("fail_on_flush", [False, True])
def test_broken_pipe_is_suppressed_without_stream_or_global_changes(
    format: ResolvedFormat,
    fail_on_flush: bool,
) -> None:
    original_stdout = sys.stdout
    stdin = io.StringIO()
    stderr = io.StringIO()
    stdout = _FailingStream(BrokenPipeError("closed pipe"), fail_on_flush=fail_on_flush)
    streams = StreamSet(
        stdin=cast(Any, stdin),
        stdout=cast(Any, stdout),
        stderr=cast(Any, stderr),
    )
    render_command_output(
        DeployResult(service="api", replicas=3, status="deployed"),
        output_contract=OutputContract(output_model=DeployResult),
        command="deploy",
        output_format=format,
        streams=streams,
    )
    assert len(stdout.write_calls) == 1
    assert stdout.flush_calls == int(fail_on_flush)
    assert stdout.closed is False
    assert cast(object, streams.stdout) is stdout
    assert streams.stdin is stdin
    assert streams.stderr is stderr
    assert sys.stdout is original_stdout
    assert stderr.getvalue() == ""


@pytest.mark.parametrize("format", [ResolvedFormat.HUMAN, ResolvedFormat.JSON])
def test_unrelated_write_errors_propagate(format: ResolvedFormat) -> None:
    stdout = _FailingStream(OSError("disk failure"))
    with pytest.raises(OSError, match="disk failure"):
        render_command_output(
            DeployResult(service="api", replicas=3, status="deployed"),
            output_contract=OutputContract(output_model=DeployResult),
            command="deploy",
            output_format=format,
            streams=_streams(stdout),
        )
    assert len(stdout.write_calls) == 1
    assert stdout.closed is False


def test_invalid_resolved_format_is_rejected_before_output() -> None:
    stdout = _OutputStream()
    with pytest.raises(TypeError, match="must be a ResolvedFormat"):
        render_command_output(
            DeployResult(service="api", replicas=3, status="deployed"),
            output_contract=OutputContract(output_model=DeployResult),
            command="deploy",
            output_format=cast(Any, "json"),
            streams=_streams(stdout),
        )
    assert stdout.text == ""
    assert stdout.write_calls == []


def test_output_import_isolated_from_frameworks() -> None:
    code = """
import os
import sys
from pathlib import Path

import cliforge
import cliforge.output

assert sys.flags.isolated == 1
assert sys.flags.dont_write_bytecode == 1
repository_root = Path(sys.argv[1])
expected_package = repository_root / "src" / "cliforge" / "__init__.py"
expected_output = repository_root / "src" / "cliforge" / "output.py"


def normalize(path: object) -> str:
    return os.path.normcase(str(Path(str(path)).resolve()))


assert cliforge.__file__ is not None
assert cliforge.output.__file__ is not None
assert normalize(cliforge.__file__) == normalize(expected_package)
assert normalize(cliforge.output.__file__) == normalize(expected_output)
assert cliforge.output.OutputContract.__name__ == "OutputContract"
assert "typer" not in sys.modules
assert "click" not in sys.modules
"""
    with tempfile.TemporaryDirectory() as temporary_directory:
        temporary_path = Path(temporary_directory)
        shadow_package = temporary_path / "cliforge"
        shadow_package.mkdir()
        (shadow_package / "__init__.py").write_text(
            'raise RuntimeError("shadow cliforge package must never be imported")\n',
            encoding="utf-8",
        )
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(temporary_path)
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c", code, str(ROOT.resolve())],
            cwd=temporary_directory,
            env=environment,
            capture_output=True,
            check=False,
            text=True,
        )
    assert result.returncode == 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"


class FlexibleResult(BaseModel):
    model_config = ConfigDict(extra="allow")
    scalar: Any = None
    mapping: dict[str, Any] | None = None
    sequence: list[Any] | None = None


@pytest.mark.parametrize("mode", ["json", "human", "custom"])
@pytest.mark.parametrize(
    "model",
    [
        MetricResult(value=float("nan")),
        FlexibleResult(scalar=float("nan")),
        FlexibleResult(scalar=float("inf")),
        FlexibleResult(scalar=float("-inf")),
        FlexibleResult(mapping={"x": float("inf")}),
        FlexibleResult(sequence=[float("nan")]),
        FlexibleResult(scalar=[{"nested": (float("-inf"),)}]),
        FlexibleResult.model_validate({"extra": float("nan")}),
        FlexibleResult(scalar=Decimal("NaN")),
        FlexibleResult(scalar={Decimal("Infinity"): "key"}),
        FlexibleResult(scalar={Decimal("-Infinity")}),
        FlexibleResult(scalar=frozenset([float("nan")])),
        FlexibleResult(scalar=Decimal("sNaN")),
    ],
)
def test_strict_preparation_precedes_rendering(model: BaseModel, mode: str) -> None:
    calls: list[BaseModel] = []

    def render(value: BaseModel) -> str:
        calls.append(value)
        return "unexpected"

    stdout = _OutputStream()
    with pytest.raises(OutputSerializationError) as caught:
        render_command_output(
            model,
            output_contract=OutputContract(
                output_model=type(model),
                human_renderer=render if mode == "custom" else None,
            ),
            command="show",
            output_format=ResolvedFormat.JSON
            if mode == "json"
            else ResolvedFormat.HUMAN,
            streams=_streams(stdout),
        )
    assert caught.value.exit_code == 5
    assert isinstance(caught.value.__cause__, ValueError)
    assert calls == []
    assert (stdout.text, stdout.write_calls, stdout.flush_calls) == ("", [], 0)


@pytest.mark.parametrize("command", [42, None])
def test_command_requires_string(command: object) -> None:
    stdout = _OutputStream()
    with pytest.raises(TypeError):
        _render_json(
            {},
            contract=OutputContract(output_model=FlexibleResult),
            command=cast(str, command),
            streams=_streams(stdout),
        )
    assert (stdout.text, stdout.write_calls, stdout.flush_calls) == ("", [], 0)


def test_declared_type_excludes_subclass_fields() -> None:
    class Extended(MetricResult):
        undeclared: str

    contract = OutputContract(output_model=MetricResult)
    model = MetricResult(value=1)
    assert contract.validate(model) is model
    stdout = _OutputStream()
    with pytest.raises(OutputValidationError) as caught:
        _render_json(
            Extended(value=1, undeclared="private"),
            contract=contract,
            streams=_streams(stdout),
        )
    assert caught.value.exit_code == 5
    assert isinstance(caught.value.__cause__, TypeError)
    assert (stdout.text, stdout.write_calls, stdout.flush_calls) == ("", [], 0)


def test_valid_untyped_data_and_renderer_selection() -> None:
    calls: list[FlexibleResult] = []

    def render(value: FlexibleResult) -> str:
        calls.append(value)
        return "finite\n"

    value = FlexibleResult(scalar=[Decimal("1.2300"), None, 2.5])
    contract = OutputContract(output_model=FlexibleResult, human_renderer=render)
    stdout = _OutputStream()
    _render_json(
        value, contract=contract, command="metrics show", streams=_streams(stdout)
    )
    result = json.loads(stdout.text)
    assert result["command"] == "metrics show"
    assert result["data"]["scalar"] == ["1.2300", None, 2.5]
    assert calls == []
    human = _OutputStream()
    render_command_output(
        value,
        output_contract=contract,
        command="metrics show",
        output_format=ResolvedFormat.HUMAN,
        streams=_streams(human),
    )
    assert len(calls) == 1 and calls[0] is value
    assert (human.text, human.write_calls, human.flush_calls) == (
        "finite\n",
        ["finite\n"],
        1,
    )
