"""TC-005 confirmation policy, interactive loop, and stream-isolation tests."""

from __future__ import annotations

import builtins
import io
import os
import subprocess
import sys
from dataclasses import FrozenInstanceError, is_dataclass
from pathlib import Path
from typing import Any, TextIO, cast

import pytest

from cliforge.confirmation import ConfirmationSpec, enforce_confirmation
from cliforge.core import ResolvedFormat, StreamSet
from cliforge.errors import (
    CLIForgeError,
    ConfirmationRequiredError,
    ErrorCode,
    UserCancelledError,
    emit_error,
    map_exception_to_envelope,
)
from cliforge.exit_codes import ExitCode

ROOT = Path(__file__).resolve().parents[1]
PROMPT = "Deploy service to production?"


Event = tuple[str, str] | tuple[str]


class _ProbeStream:
    """In-memory stream that records calls and supports injected failures."""

    def __init__(
        self,
        initial: str = "",
        *,
        tty: bool = False,
        events: list[Event] | None = None,
        read_error: BaseException | None = None,
        write_error: BaseException | None = None,
        flush_error: BaseException | None = None,
    ) -> None:
        self._buffer = io.StringIO(initial)
        self._tty = tty
        self._events = events if events is not None else []
        self._read_error = read_error
        self._write_error = write_error
        self._flush_error = flush_error
        self.isatty_calls = 0
        self.readline_calls = 0
        self.write_calls = 0
        self.flush_calls = 0

    @property
    def closed(self) -> bool:
        return self._buffer.closed

    def close(self) -> None:
        self._buffer.close()

    def getvalue(self) -> str:
        return self._buffer.getvalue()

    def isatty(self) -> bool:
        self.isatty_calls += 1
        return self._tty

    def write(self, s: str, /) -> int:
        self.write_calls += 1
        if self._write_error is not None:
            raise self._write_error
        self._events.append(("write", s))
        return self._buffer.write(s)

    def flush(self) -> None:
        self.flush_calls += 1
        if self._flush_error is not None:
            raise self._flush_error
        self._events.append(("flush",))
        self._buffer.flush()

    def readline(self, size: int = -1, /) -> str:
        self.readline_calls += 1
        self._events.append(("readline",))
        if self._read_error is not None:
            raise self._read_error
        return self._buffer.readline(size)


def _streams(
    *,
    stdin_text: str = "",
    stdin_tty: bool = False,
    events: list[Event] | None = None,
    stdout_tty: bool = False,
    stderr_tty: bool = False,
    read_error: BaseException | None = None,
    write_error: BaseException | None = None,
    flush_error: BaseException | None = None,
) -> tuple[StreamSet, _ProbeStream, _ProbeStream, _ProbeStream]:
    stdin = _ProbeStream(
        stdin_text, tty=stdin_tty, events=events, read_error=read_error
    )
    stdout = _ProbeStream(tty=stdout_tty, events=events)
    stderr = _ProbeStream(
        tty=stderr_tty,
        events=events,
        write_error=write_error,
        flush_error=flush_error,
    )
    streams = StreamSet(
        stdin=cast(TextIO, stdin),
        stdout=cast(TextIO, stdout),
        stderr=cast(TextIO, stderr),
    )
    return streams, stdin, stdout, stderr


def test_confirmation_spec_is_immutable_declarative_value() -> None:
    spec = ConfirmationSpec(prompt=PROMPT)
    optional = ConfirmationSpec(prompt="Proceed?", required=False)

    assert is_dataclass(spec)
    assert spec.prompt == PROMPT
    assert spec.required is True
    assert optional.prompt == "Proceed?"
    assert optional.required is False
    assert spec == ConfirmationSpec(prompt=PROMPT)
    assert hash(spec) == hash(ConfirmationSpec(prompt=PROMPT))
    mutable = cast(Any, spec)
    with pytest.raises(FrozenInstanceError):
        mutable.prompt = "Changed?"
    with pytest.raises(FrozenInstanceError):
        mutable.required = False
    with pytest.raises(TypeError):
        cast(Any, ConfirmationSpec)("positional")


def test_noninteractive_without_yes_requires_confirmation() -> None:
    events: list[Event] = []
    streams, stdin, stdout, stderr = _streams(
        stdin_text="y\n", stdin_tty=False, events=events
    )
    spec = ConfirmationSpec(prompt=PROMPT)

    with pytest.raises(ConfirmationRequiredError) as caught:
        enforce_confirmation("deploy", spec, False, streams)

    exc = caught.value
    assert isinstance(exc, CLIForgeError)
    assert exc.exit_code is ExitCode.CONFIRMATION_REQUIRED
    assert int(exc.exit_code) == 4
    assert exc.error_code is ErrorCode.CONFIRMATION_REQUIRED
    assert exc.category == "confirmation"
    assert str(exc) == (
        "Operation 'deploy' requires explicit confirmation. "
        "Re-run with --yes in non-interactive mode."
    )
    assert exc.details == {"operation": "deploy", "requires_yes": True}
    assert stdin.isatty_calls == 1
    assert stdin.readline_calls == 0
    assert stdin.getvalue() == "y\n"
    assert stdout.isatty_calls == 0
    assert stderr.isatty_calls == 0
    assert stdout.write_calls == 0
    assert stderr.write_calls == 0
    assert stderr.flush_calls == 0
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == ""
    assert events == []
    assert not stdin.closed and not stdout.closed and not stderr.closed

    envelope = map_exception_to_envelope(exc, command="deploy")
    assert envelope is not None
    e = envelope.error
    assert (
        e.code,
        e.category,
        e.exit_code,
        e.command,
        e.message,
        e.details,
    ) == (
        "CONFIRMATION_REQUIRED",
        "confirmation",
        4,
        "deploy",
        (
            "Operation 'deploy' requires explicit confirmation. "
            "Re-run with --yes in non-interactive mode."
        ),
        {"operation": "deploy", "requires_yes": True},
    )


def test_noninteractive_confirmation_matches_golden_fixture_2a() -> None:
    spec = ConfirmationSpec(prompt=PROMPT)
    streams, stdin, stdout, stderr = _streams(stdin_text="y\n", stdin_tty=False)

    with pytest.raises(ConfirmationRequiredError) as caught:
        enforce_confirmation("deploy", spec, False, streams)

    assert stdin.readline_calls == 0
    assert stdout.write_calls == 0 and stderr.write_calls == 0
    assert stdout.getvalue() == "" and stderr.getvalue() == ""

    envelope = map_exception_to_envelope(caught.value, command="deploy")
    assert envelope is not None
    error_bytes = io.BytesIO()
    output_bytes = io.BytesIO()
    with (
        io.TextIOWrapper(error_bytes, encoding="utf-8", newline="\n") as error_stream,
        io.TextIOWrapper(output_bytes, encoding="utf-8", newline="\n") as out_stream,
    ):
        emit_error(
            envelope,
            output_format=ResolvedFormat.JSON,
            streams=StreamSet(stdout=out_stream, stderr=error_stream),
        )
        emitted = error_bytes.getvalue()
        captured_stdout = output_bytes.getvalue()

    expected = (
        ROOT / "tests" / "fixtures" / "error_confirmation_required.golden.json"
    ).read_bytes()
    assert emitted == expected
    assert captured_stdout == b""


@pytest.mark.parametrize("response", ["y\n", "Y\n", "yes\n", "YES\n", "  YeS \n"])
def test_interactive_affirmative_response_continues(response: str) -> None:
    events: list[Event] = []
    streams, stdin, stdout, stderr = _streams(
        stdin_text=response, stdin_tty=True, events=events
    )
    spec = ConfirmationSpec(prompt=PROMPT)

    enforce_confirmation("deploy", spec, False, streams)

    expected_prompt = f"{PROMPT} [y/N]: "
    assert stderr.getvalue() == expected_prompt
    assert events == [
        ("write", expected_prompt),
        ("flush",),
        ("readline",),
    ]
    assert stdin.isatty_calls == 1
    assert stdout.isatty_calls == 0
    assert stderr.isatty_calls == 0
    assert stdout.write_calls == 0
    assert stdin.readline_calls == 1
    assert stderr.write_calls == 1
    assert stderr.flush_calls == 1
    assert stdout.getvalue() == ""
    assert not stdin.closed and not stdout.closed and not stderr.closed


@pytest.mark.parametrize(
    "response", ["n\n", "N\n", "\n", "", "yeah\n", "ok\n", "true\n"]
)
def test_interactive_negative_unknown_or_eof_cancels(response: str) -> None:
    events: list[Event] = []
    streams, stdin, stdout, stderr = _streams(
        stdin_text=response, stdin_tty=True, events=events
    )
    spec = ConfirmationSpec(prompt=PROMPT)

    with pytest.raises(UserCancelledError) as caught:
        enforce_confirmation("deploy", spec, False, streams)

    exc = caught.value
    assert isinstance(exc, CLIForgeError)
    assert exc.exit_code is ExitCode.USER_CANCELLED
    assert int(exc.exit_code) == 3
    assert exc.error_code is ErrorCode.USER_CANCELLED
    assert exc.category == "cancellation"
    assert str(exc) == "Operation cancelled."
    assert exc.details == {}
    expected_prompt = f"{PROMPT} [y/N]: "
    assert stderr.getvalue() == expected_prompt
    assert events == [
        ("write", expected_prompt),
        ("flush",),
        ("readline",),
    ]
    assert stdout.getvalue() == ""
    assert stdout.isatty_calls == 0
    assert stdout.write_calls == 0
    assert stdin.readline_calls == 1
    assert stderr.write_calls == 1
    assert stderr.flush_calls == 1
    assert not stdin.closed and not stdout.closed and not stderr.closed

    envelope = map_exception_to_envelope(exc, command="deploy")
    assert envelope is not None
    assert (
        envelope.error.code,
        envelope.error.category,
        envelope.error.exit_code,
        envelope.error.details,
    ) == ("USER_CANCELLED", "cancellation", 3, {})


@pytest.mark.parametrize("stdin_tty", [True, False])
def test_yes_bypasses_without_inspecting_or_touching_streams(
    stdin_tty: bool,
) -> None:
    events: list[Event] = []
    streams, stdin, stdout, stderr = _streams(
        stdin_text="n\n", stdin_tty=stdin_tty, events=events
    )
    spec = ConfirmationSpec(prompt=PROMPT)

    enforce_confirmation("deploy", spec, True, streams)

    assert events == []
    assert stdin.isatty_calls == 0
    assert stdout.isatty_calls == 0
    assert stderr.isatty_calls == 0
    assert stdin.readline_calls == 0
    assert stdout.write_calls == 0
    assert stderr.write_calls == 0
    assert stderr.flush_calls == 0
    assert stdin.getvalue() == "n\n"
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == ""
    assert not stdin.closed and not stdout.closed and not stderr.closed


@pytest.mark.parametrize("stdin_tty", [False, True])
@pytest.mark.parametrize("yes", [False, True])
def test_optional_confirmation_is_noop(stdin_tty: bool, yes: bool) -> None:
    events: list[Event] = []
    streams, stdin, stdout, stderr = _streams(
        stdin_text="y\n", stdin_tty=stdin_tty, events=events
    )
    spec = ConfirmationSpec(prompt=PROMPT, required=False)

    enforce_confirmation("status", spec, yes, streams)

    assert events == []
    assert stdin.isatty_calls == 0
    assert stdout.isatty_calls == 0
    assert stderr.isatty_calls == 0
    assert stdin.readline_calls == 0
    assert stdout.write_calls == 0
    assert stderr.write_calls == 0
    assert stderr.flush_calls == 0
    assert stdin.getvalue() == "y\n"
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == ""
    assert not stdin.closed and not stdout.closed and not stderr.closed


@pytest.mark.parametrize("failure", ["write", "flush", "read"])
def test_stream_failures_propagate_and_never_approve(failure: str) -> None:
    events: list[Event] = []
    error = OSError("synthetic I/O failure")
    streams, stdin, stdout, stderr = _streams(
        stdin_text="y\n",
        stdin_tty=True,
        events=events,
        read_error=error if failure == "read" else None,
        write_error=error if failure == "write" else None,
        flush_error=error if failure == "flush" else None,
    )
    spec = ConfirmationSpec(prompt=PROMPT)

    with pytest.raises(OSError) as caught:
        enforce_confirmation("deploy", spec, False, streams)

    assert caught.value is error
    assert stdout.getvalue() == ""
    assert stdout.write_calls == 0
    assert stdout.isatty_calls == 0
    expected_prompt = f"{PROMPT} [y/N]: "
    if failure == "write":
        assert events == []
        assert stderr.write_calls == 1
        assert stderr.flush_calls == 0
        assert stdin.readline_calls == 0
    elif failure == "flush":
        assert events == [("write", expected_prompt)]
        assert stderr.write_calls == 1
        assert stderr.flush_calls == 1
        assert stdin.readline_calls == 0
    else:
        assert events == [("write", expected_prompt), ("flush",), ("readline",)]
        assert stderr.getvalue() == expected_prompt
        assert stderr.write_calls == 1
        assert stderr.flush_calls == 1
        assert stdin.readline_calls == 1
    assert not stdin.closed and not stdout.closed and not stderr.closed


def test_global_streams_and_builtin_input_are_untouched(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    global_in = _ProbeStream("n\n", tty=False)
    global_out = _ProbeStream(tty=False)
    global_err = _ProbeStream(tty=False)
    monkeypatch.setattr(sys, "stdin", global_in)
    monkeypatch.setattr(sys, "stdout", global_out)
    monkeypatch.setattr(sys, "stderr", global_err)

    def forbidden_input(*args: object, **kwargs: object) -> str:
        raise AssertionError("builtins.input must not be called")

    monkeypatch.setattr(builtins, "input", forbidden_input)

    events: list[Event] = []
    streams, stdin, stdout, stderr = _streams(
        stdin_text="n\n", stdin_tty=True, events=events
    )
    spec = ConfirmationSpec(prompt=PROMPT)

    with pytest.raises(UserCancelledError):
        enforce_confirmation("deploy", spec, False, streams)

    assert sys.stdin is global_in
    assert sys.stdout is global_out
    assert sys.stderr is global_err
    assert global_in.readline_calls == 0
    assert global_out.write_calls == 0
    assert global_err.write_calls == 0
    assert global_out.getvalue() == "" and global_err.getvalue() == ""
    assert stderr.getvalue() == f"{PROMPT} [y/N]: "
    assert stdout.getvalue() == ""
    assert not stdin.closed and not stdout.closed and not stderr.closed


def test_confirmation_module_import_is_framework_independent(tmp_path: Path) -> None:
    shadow = tmp_path / "cliforge"
    shadow.mkdir()
    (shadow / "__init__.py").write_text('raise RuntimeError("shadow")')
    code = """import importlib, sys
from pathlib import Path
m = importlib.import_module("cliforge.confirmation")
assert Path(m.__file__).resolve() == Path(sys.argv[1])
assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert not {"typer", "click"}.intersection(sys.modules)
assert hasattr(m, "ConfirmationSpec") and callable(m.enforce_confirmation)"""
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            code,
            str(ROOT / "src" / "cliforge" / "confirmation.py"),
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        check=True,
    )
