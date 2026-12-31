"""TC-004 wire contracts, classification boundaries and stderr isolation."""

import io
import json
import os
import subprocess
import sys
from enum import IntEnum, StrEnum
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import typer
from pydantic import BaseModel, StrictInt, ValidationError

from cliforge.core import ResolvedFormat, StreamSet
from cliforge.errors import (
    CLIForgeError,
    ConfirmationRequiredError,
    ErrorCode,
    ErrorEnvelope,
    SecretRedactor,
    UnsupportedOutputError,
    UserCancelledError,
    emit_error,
    map_exception_to_envelope,
)
from cliforge.exit_codes import RESERVED_EXIT_CODES, ExitCode
from cliforge.output import (
    OutputContract,
    OutputSerializationError,
    OutputValidationError,
)

ROOT = Path(__file__).resolve().parents[1]


def test_registries() -> None:
    assert issubclass(ExitCode, IntEnum) and issubclass(ErrorCode, StrEnum)
    assert {k: int(v) for k, v in ExitCode.__members__.items()} == {
        "SUCCESS": 0,
        "COMMAND_ERROR": 1,
        "USAGE_ERROR": 2,
        "USER_CANCELLED": 3,
        "CONFIRMATION_REQUIRED": 4,
        "OUTPUT_ERROR": 5,
        "UNSUPPORTED_OUTPUT": 6,
        "INTERNAL_ERROR": 10,
        "INTERRUPTED": 130,
    }
    assert isinstance(RESERVED_EXIT_CODES, frozenset) and RESERVED_EXIT_CODES == {
        2,
        3,
        4,
        5,
        6,
        10,
        130,
    }
    names = [
        "USAGE_ERROR",
        "VALIDATION_ERROR",
        "USER_CANCELLED",
        "CONFIRMATION_REQUIRED",
        "OUTPUT_VALIDATION_ERROR",
        "OUTPUT_SERIALIZATION_ERROR",
        "UNSUPPORTED_OUTPUT_FORMAT",
        "COMMAND_ERROR",
        "INTERNAL_ERROR",
        "INTERRUPTED",
    ]
    assert {k: str(v) for k, v in ErrorCode.__members__.items()} == {
        k: k for k in names
    }


def mapped(
    exc: BaseException, command: str | None = None, debug: bool = False
) -> ErrorEnvelope:
    envelope = map_exception_to_envelope(exc, command=command, debug=debug)
    assert envelope is not None
    return envelope


@pytest.mark.parametrize(
    "n", [0, 1, 2, 3, 4, 5, 6, 10, 130, 7, 9, 11, 42, 129, 131, 255]
)
def test_host_exit(n: int) -> None:
    envelope = map_exception_to_envelope(typer.Exit(n))
    if n == 0:
        assert envelope is None
        return
    assert envelope is not None
    e = envelope.error
    assert (e.code, e.category) == ("COMMAND_ERROR", "execution")
    if n in RESERVED_EXIT_CODES:
        assert (e.exit_code, e.details) == (
            1,
            {"host_exit_code": n, "remapped_from_reserved": True},
        )
    else:
        assert (e.exit_code, e.details) == (n, {} if n == 1 else {"host_exit_code": n})


class SyntaxFailure(Exception):
    exit_code = 2
    ctx = None
    message = "bad syntax"

    def format_message(self) -> str:
        return self.message


class Misleading(Exception):
    exit_code = 42
    message = "not a usage error"


@pytest.mark.parametrize(
    ("exc", "code", "category", "status"),
    [
        (SyntaxFailure(), "USAGE_ERROR", "usage", 2),
        (typer.BadParameter("raw"), "VALIDATION_ERROR", "validation", 2),
        (ConfirmationRequiredError(), "CONFIRMATION_REQUIRED", "confirmation", 4),
        (UserCancelledError(), "USER_CANCELLED", "cancellation", 3),
        (typer.Abort(), "USER_CANCELLED", "cancellation", 3),
        (KeyboardInterrupt(), "INTERRUPTED", "cancellation", 130),
        (OutputValidationError(), "OUTPUT_VALIDATION_ERROR", "output", 5),
        (OutputSerializationError(), "OUTPUT_SERIALIZATION_ERROR", "output", 5),
        (UnsupportedOutputError(), "UNSUPPORTED_OUTPUT_FORMAT", "unsupported", 6),
        (CLIForgeError(), "COMMAND_ERROR", "execution", 1),
        (Misleading(), "INTERNAL_ERROR", "internal", 10),
        (RuntimeError("raw"), "INTERNAL_ERROR", "internal", 10),
        (typer.Exit(-1), "INTERNAL_ERROR", "internal", 10),
    ],
)
def test_classification(
    exc: BaseException, code: str, category: str, status: int
) -> None:
    e = mapped(exc).error
    assert (e.code, e.category, e.exit_code, e.details, e.command) == (
        code,
        category,
        status,
        {},
        None,
    )
    if isinstance(exc, (OutputValidationError, OutputSerializationError)):
        assert isinstance(exc, CLIForgeError) and exc.exit_code == 5


class HostStatus(IntEnum):
    OK = 0
    CUSTOM = 42


class DeployResult(BaseModel):
    replicas: StrictInt


def test_validation_and_golden_frames() -> None:
    with pytest.raises(OutputValidationError) as caught:
        OutputContract(output_model=DeployResult).validate(
            {"replicas": "unprintable-input"}
        )
    cause = caught.value.__cause__
    assert isinstance(cause, ValidationError)
    e = mapped(cause).error
    assert (e.code, e.category, e.exit_code) == ("VALIDATION_ERROR", "validation", 2)
    assert e.details == {
        "model": "DeployResult",
        "validation_errors": [
            {
                "loc": ["[field]"],
                "msg": "Input should be a valid integer",
                "type": "int_type",
            }
        ],
    }
    cases = [
        (
            ConfirmationRequiredError(
                "Operation 'deploy' requires explicit confirmation. Re-run with --yes in non-interactive mode.",
                details={"operation": "deploy", "requires_yes": True},
            ),
            "deploy",
            "confirmation_required",
        ),
        (
            UnsupportedOutputError(
                "Command 'status' does not declare a structured output contract and cannot emit JSON.",
                details={
                    "requested_mode": "json",
                    "supported_modes": ["auto", "human"],
                },
            ),
            "status",
            "unsupported_output",
        ),
        (caught.value, "deploy", "output_validation"),
    ]
    for exc, command, fixture in cases:
        buffer = io.BytesIO()
        with io.TextIOWrapper(buffer, encoding="utf-8", newline="\n") as stderr:
            emit_error(
                mapped(exc, command),
                output_format=ResolvedFormat.JSON,
                streams=StreamSet(stderr=stderr),
            )
            assert (
                buffer.getvalue()
                == (
                    ROOT / "tests" / "fixtures" / f"error_{fixture}.golden.json"
                ).read_bytes()
            )


@pytest.mark.parametrize("debug", [False, True])
def test_redaction_and_traceback(debug: bool) -> None:
    short = "tiny"
    secret = "tok.[x]"
    longer = secret + "tail"
    env = {
        f"app_{k}": v
        for k, v in zip(
            [
                "key",
                "secret",
                "token",
                "password",
                "passwd",
                "credential",
                "auth",
                "private",
                "dsn",
            ],
            [
                secret,
                longer,
                secret,
                "fourth!",
                "fifth!",
                "sixth!",
                "seventh!",
                "eighth!",
                "ninth!",
            ],
            strict=True,
        )
    }
    with patch.dict(
        os.environ, {**env, "key_short": short, "ordinary": "public-value"}, clear=True
    ):
        raw = f"{longer} {secret} {secret} Bearer abc.xyz Basic dXNlcjpw café"
        assert SecretRedactor().text(short + " public-value") == short + " public-value"
        assert all(SecretRedactor().text(v) == "[REDACTED]" for v in env.values())
        try:
            raise ValueError("raw cause")
        except ValueError as cause:
            try:
                raise CLIForgeError(raw, details={secret: [{"nested": raw}]}) from cause
            except CLIForgeError as exc:
                envelope = mapped(exc, command=longer, debug=debug)
        e = envelope.error
        assert e.command == "[REDACTED]" and e.details["[REDACTED]"] == [
            {"nested": e.message}
        ]
        assert (
            e.message
            == "[REDACTED] [REDACTED] [REDACTED] Bearer [REDACTED] Basic [REDACTED] café"
        )
        assert ("traceback" in e.details) == debug
        if debug:
            assert "test_redaction_and_traceback" in str(e.details["traceback"])
        for fmt in ResolvedFormat:
            with (
                io.BytesIO() as raw_bytes,
                io.TextIOWrapper(raw_bytes, encoding="utf-8", newline="\n") as stderr,
            ):
                emit_error(
                    envelope, output_format=fmt, streams=StreamSet(stderr=stderr)
                )
                data = raw_bytes.getvalue()
                assert "café".encode() in data
                assert all(
                    x.encode() not in data
                    for x in (secret, "abc.xyz", "dXNlcjpw", "raw cause")
                )
                if fmt is ResolvedFormat.HUMAN:
                    assert data.decode() == f"Error [COMMAND_ERROR]: {e.message}\n"
                else:
                    assert json.loads(data) == envelope.model_dump(mode="json")


@pytest.mark.parametrize("scheme", ["Bearer", "Basic"])
@pytest.mark.parametrize("delimiter", [";", ",", '"', "'"])
def test_auth_delimiters_do_not_hide_environment_secrets(
    scheme: str, delimiter: str
) -> None:
    secret = f"part1{delimiter}part2"
    with patch.dict(os.environ, {"API_TOKEN": secret}, clear=True):
        redactor = SecretRedactor()
        raw = f"Authorization: {scheme} {secret} suffix"
        expected = f"Authorization: {scheme} [REDACTED] suffix"
        result = redactor.text(raw)
        assert result == expected
        assert "part1" not in result and "part2" not in result
        envelope = mapped(CLIForgeError(raw))
        assert envelope.error.message == expected
        wire = envelope.model_dump_json()
        assert secret not in wire and "part1" not in wire and "part2" not in wire


def test_overlapping_environment_secrets_redact_union() -> None:
    with patch.dict(
        os.environ, {"API_TOKEN": "123456", "DB_PASSWORD": "456789"}, clear=True
    ):
        redactor = SecretRedactor()
        result = redactor.text("xx123456789yy")
        assert result == "xx[REDACTED]yy"
        envelope = mapped(CLIForgeError("xx123456789yy"))
        assert envelope.error.message == "xx[REDACTED]yy"
        wire = envelope.model_dump_json()
        assert all(value not in wire for value in ("123456", "456789", "789"))


def test_intenum_host_exit_codes() -> None:
    reserved = mapped(typer.Exit(ExitCode.CONFIRMATION_REQUIRED)).error
    assert (
        reserved.code,
        reserved.category,
        reserved.exit_code,
        reserved.details,
    ) == (
        "COMMAND_ERROR",
        "execution",
        1,
        {"host_exit_code": 4, "remapped_from_reserved": True},
    )
    assert type(reserved.details["host_exit_code"]) is int
    custom = mapped(typer.Exit(HostStatus.CUSTOM)).error
    assert (custom.code, custom.category, custom.exit_code, custom.details) == (
        "COMMAND_ERROR",
        "execution",
        42,
        {"host_exit_code": 42},
    )
    assert type(custom.exit_code) is int
    assert type(custom.details["host_exit_code"]) is int
    assert map_exception_to_envelope(typer.Exit(HostStatus.OK)) is None


@pytest.mark.parametrize("value", [True, False])
def test_boolean_host_exit_codes_are_rejected(value: bool) -> None:
    e = mapped(typer.Exit(value)).error
    assert (e.code, e.category, e.exit_code, e.details) == (
        "INTERNAL_ERROR",
        "internal",
        10,
        {},
    )


@pytest.mark.parametrize("fmt", list(ResolvedFormat))
@pytest.mark.parametrize("failure", [None, "write", "flush", "other"])
def test_stream_boundary(fmt: ResolvedFormat, failure: str | None) -> None:
    out, err = Mock(), Mock()
    streams = StreamSet(stdout=out, stderr=err)
    if failure in ("write", "flush"):
        getattr(err, failure).side_effect = BrokenPipeError()
    if failure == "other":
        err.write.side_effect = OSError("unavailable")

    def emit() -> None:
        emit_error(mapped(CLIForgeError("problem")), streams=streams, output_format=fmt)

    if failure == "other":
        with pytest.raises(OSError):
            emit()
    else:
        emit()
    assert not out.mock_calls and streams.stdout is out and streams.stderr is err
    err.write.assert_called_once()
    assert err.flush.call_count == int(failure not in ("write", "other"))
    err.close.assert_not_called()


def test_preparation_failure_is_atomic() -> None:
    out, err = Mock(), Mock()
    with pytest.raises(ValueError):
        emit_error(
            mapped(CLIForgeError(details={"value": float("nan")})),
            streams=StreamSet(stdout=out, stderr=err),
            output_format=ResolvedFormat.JSON,
        )
    assert not out.mock_calls and not err.mock_calls


def test_traceback_frame_names_are_redacted() -> None:
    def synthetic_token() -> None:
        raise RuntimeError()

    with patch.dict(os.environ, {"APP_TOKEN": "synthetic_token"}, clear=True):
        with pytest.raises(RuntimeError) as caught:
            synthetic_token()
        envelope = mapped(caught.value, debug=True)
        trace = str(envelope.error.details["traceback"])
        assert "in [REDACTED]" in trace
        assert "synthetic_token" not in envelope.model_dump_json()


@pytest.mark.parametrize("module", ["exit_codes", "errors", "output"])
def test_isolated_import(tmp_path: Path, module: str) -> None:
    shadow = tmp_path / "cliforge"
    shadow.mkdir()
    (shadow / "__init__.py").write_text('raise RuntimeError("shadow")')
    code = """import importlib,sys
from pathlib import Path
m=importlib.import_module('cliforge.'+sys.argv[1]); assert Path(m.__file__).resolve()==Path(sys.argv[2])
assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert not {'typer','click'}.intersection(sys.modules)"""
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            code,
            module,
            str(ROOT / "src" / "cliforge" / f"{module}.py"),
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        check=True,
    )
