"""Core stream, execution configuration, and TTY negotiation tests for TC-002."""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
from dataclasses import FrozenInstanceError, fields, is_dataclass
from enum import StrEnum
from itertools import product
from pathlib import Path
from typing import Any, cast

import pytest

from cliforge.core import (
    ExecutionConfig,
    OutputMode,
    ResolvedFormat,
    StreamSet,
    can_prompt_interactively,
    is_stream_tty,
    resolve_output_format,
)

ROOT = Path(__file__).resolve().parents[1]


class _ProbeStream(io.StringIO):
    def __init__(
        self,
        *,
        result: object = False,
        error: BaseException | None = None,
    ) -> None:
        super().__init__()
        self._result = result
        self._error = error
        self.isatty_calls = 0

    def isatty(self) -> Any:
        self.isatty_calls += 1
        if self._error is not None:
            raise self._error
        return self._result


class _NonCallableIsatty:
    isatty: bool = True


class _AccessErrorIsatty:
    def __init__(self, error: ValueError | OSError) -> None:
        self._error = error

    @property
    def isatty(self) -> Any:
        raise self._error


def _stream_set(
    *,
    stdin_tty: bool = False,
    stdout_tty: bool = False,
    stderr_tty: bool = False,
) -> StreamSet:
    return StreamSet(
        stdin=_ProbeStream(result=stdin_tty),
        stdout=_ProbeStream(result=stdout_tty),
        stderr=_ProbeStream(result=stderr_tty),
    )


def test_streamset_defaults_use_current_streams(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first_stdin = _ProbeStream(result=True)
    first_stdout = _ProbeStream(result=True)
    first_stderr = _ProbeStream(result=True)
    monkeypatch.setattr(sys, "stdin", first_stdin)
    monkeypatch.setattr(sys, "stdout", first_stdout)
    monkeypatch.setattr(sys, "stderr", first_stderr)

    first = StreamSet()
    assert first.stdin is first_stdin
    assert first.stdout is first_stdout
    assert first.stderr is first_stderr
    assert first_stdin.isatty_calls == 0
    assert first_stdout.isatty_calls == 0
    assert first_stderr.isatty_calls == 0

    second_stdin = io.StringIO()
    second_stdout = io.StringIO()
    second_stderr = io.StringIO()
    monkeypatch.setattr(sys, "stdin", second_stdin)
    monkeypatch.setattr(sys, "stdout", second_stdout)
    monkeypatch.setattr(sys, "stderr", second_stderr)

    second = StreamSet()
    assert second.stdin is second_stdin
    assert second.stdout is second_stdout
    assert second.stderr is second_stderr
    assert first.stdin is first_stdin
    assert first.stdout is first_stdout
    assert first.stderr is first_stderr
    assert first.stdin is not second.stdin
    assert first.stdout is not second.stdout
    assert first.stderr is not second.stderr
    assert first is not second


def test_streamset_preserves_injected_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    current_in = io.StringIO()
    current_out = io.StringIO()
    current_err = io.StringIO()
    monkeypatch.setattr(sys, "stdin", current_in)
    monkeypatch.setattr(sys, "stdout", current_out)
    monkeypatch.setattr(sys, "stderr", current_err)

    injected_in = io.StringIO()
    injected_out = io.StringIO()
    injected_err = io.StringIO()
    streams = StreamSet(stdin=injected_in, stdout=injected_out, stderr=injected_err)
    assert streams.stdin is injected_in
    assert streams.stdout is injected_out
    assert streams.stderr is injected_err
    assert is_dataclass(streams)
    mutable_streams = cast(Any, streams)
    with pytest.raises(FrozenInstanceError):
        mutable_streams.stdin = io.StringIO()

    shared = io.StringIO()
    aliased = StreamSet(stdin=shared, stdout=shared, stderr=shared)
    assert aliased.stdin is shared
    assert aliased.stdout is shared
    assert aliased.stderr is shared

    partial = StreamSet(stdout=injected_out)
    assert partial.stdin is current_in
    assert partial.stdout is injected_out
    assert partial.stderr is current_err

    partial_other = StreamSet(stdin=injected_in, stderr=injected_err)
    assert partial_other.stdin is injected_in
    assert partial_other.stdout is current_out
    assert partial_other.stderr is injected_err
    assert partial_other.stdout is not injected_out

    with pytest.raises(TypeError):
        cast(Any, StreamSet)(injected_in, injected_out, injected_err)


def test_mode_values_and_types() -> None:
    assert issubclass(OutputMode, StrEnum)
    assert issubclass(ResolvedFormat, StrEnum)
    assert not issubclass(OutputMode, ResolvedFormat)
    assert not issubclass(ResolvedFormat, OutputMode)
    assert [member.value for member in OutputMode] == ["auto", "human", "json"]
    assert [member.value for member in ResolvedFormat] == ["human", "json"]
    assert str(OutputMode.AUTO) == "auto"
    assert str(OutputMode.HUMAN) == "human"
    assert str(OutputMode.JSON) == "json"
    assert str(ResolvedFormat.HUMAN) == "human"
    assert str(ResolvedFormat.JSON) == "json"
    assert OutputMode("auto") is OutputMode.AUTO
    assert ResolvedFormat("json") is ResolvedFormat.JSON
    assert type(OutputMode.HUMAN) is OutputMode
    assert type(ResolvedFormat.HUMAN) is ResolvedFormat

    with pytest.raises(ValueError):
        OutputMode("bogus")
    with pytest.raises(ValueError):
        OutputMode("AUTO")
    with pytest.raises(ValueError):
        ResolvedFormat("auto")

    stdout_probe = _ProbeStream(error=AssertionError("invalid input must not probe"))
    streams = StreamSet(
        stdin=_ProbeStream(), stdout=stdout_probe, stderr=_ProbeStream()
    )
    invalid_modes: tuple[object, ...] = (
        "auto",
        "human",
        "json",
        ResolvedFormat.HUMAN,
        ResolvedFormat.JSON,
        None,
        1,
    )
    for invalid_mode in invalid_modes:
        with pytest.raises(TypeError):
            resolve_output_format(cast(Any, invalid_mode), streams)
    assert stdout_probe.isatty_calls == 0


def test_execution_config_defaults_and_overrides() -> None:
    config = ExecutionConfig()
    assert config.output_mode is OutputMode.AUTO
    assert config.yes is False
    assert config.debug is False
    assert [item.name for item in fields(ExecutionConfig)] == [
        "output_mode",
        "yes",
        "debug",
    ]
    assert list(ExecutionConfig.__annotations__) == ["output_mode", "yes", "debug"]
    assert set(vars(config)) == {"output_mode", "yes", "debug"}
    for forbidden_name in ("output_option", "yes_option", "discover_option"):
        assert not hasattr(config, forbidden_name)
        assert not hasattr(ExecutionConfig, forbidden_name)
    assert is_dataclass(config)
    mutable_config = cast(Any, config)
    with pytest.raises(FrozenInstanceError):
        mutable_config.yes = True

    override = ExecutionConfig(output_mode=OutputMode.JSON, yes=True, debug=True)
    assert override.output_mode is OutputMode.JSON
    assert override.yes is True
    assert override.debug is True

    second_default = ExecutionConfig()
    assert second_default is not config
    assert second_default == config
    assert override is not config
    assert override != config

    with pytest.raises(TypeError):
        cast(Any, ExecutionConfig)(OutputMode.JSON)


def test_is_stream_tty() -> None:
    true_probe = _ProbeStream(result=True)
    assert is_stream_tty(true_probe) is True
    assert true_probe.isatty_calls == 1

    false_probe = _ProbeStream(result=False)
    assert is_stream_tty(false_probe) is False
    assert false_probe.isatty_calls == 1

    assert is_stream_tty(object()) is False
    assert is_stream_tty(_NonCallableIsatty()) is False
    assert is_stream_tty(io.StringIO()) is False
    assert is_stream_tty(None) is False

    for malformed in (1, 0, "true", "yes", [True], object(), None):
        probe = _ProbeStream(result=malformed)
        assert is_stream_tty(probe) is False
        assert probe.isatty_calls == 1

    for error in (ValueError("closed"), OSError("unavailable")):
        probe = _ProbeStream(error=error)
        assert is_stream_tty(probe) is False
        assert probe.isatty_calls == 1

    stdin_probe = _ProbeStream(result=False)
    stdout_probe = _ProbeStream(result=False)
    stderr_probe = _ProbeStream(result=True)
    streams = StreamSet(stdin=stdin_probe, stdout=stdout_probe, stderr=stderr_probe)
    assert is_stream_tty(streams.stderr) is True
    assert stderr_probe.isatty_calls == 1
    assert stdin_probe.isatty_calls == 0
    assert stdout_probe.isatty_calls == 0


def test_closed_stringio_is_not_tty() -> None:
    stream = io.StringIO()
    stream.close()
    assert is_stream_tty(stream) is False


@pytest.mark.parametrize("error", [ValueError("closed"), OSError("unavailable")])
def test_isatty_attribute_access_errors_return_false(
    error: ValueError | OSError,
) -> None:
    assert is_stream_tty(_AccessErrorIsatty(error)) is False


@pytest.mark.parametrize("error_type", [RuntimeError, TypeError, AttributeError])
def test_unexpected_probe_error_propagates(error_type: type[Exception]) -> None:
    probe = _ProbeStream(error=error_type("probe failure"))
    with pytest.raises(error_type) as excinfo:
        is_stream_tty(probe)
    assert str(excinfo.value) == "probe failure"
    assert probe.isatty_calls == 1


def test_output_format_matrix() -> None:
    for stdin_tty, stdout_tty, stderr_tty in product((False, True), repeat=3):
        stdin_probe = _ProbeStream(result=stdin_tty)
        stdout_probe = _ProbeStream(result=stdout_tty)
        stderr_probe = _ProbeStream(result=stderr_tty)
        streams = StreamSet(
            stdin=stdin_probe,
            stdout=stdout_probe,
            stderr=stderr_probe,
        )
        row = (stdin_tty, stdout_tty, stderr_tty)
        expected_auto = ResolvedFormat.HUMAN if stdout_tty else ResolvedFormat.JSON
        assert resolve_output_format(OutputMode.AUTO, streams) is expected_auto, (
            f"AUTO row {row}"
        )
        assert stdin_probe.isatty_calls == 0, f"AUTO row {row}"
        assert stdout_probe.isatty_calls == 1, f"AUTO row {row}"
        assert stderr_probe.isatty_calls == 0, f"AUTO row {row}"

        for mode, expected in (
            (OutputMode.HUMAN, ResolvedFormat.HUMAN),
            (OutputMode.JSON, ResolvedFormat.JSON),
        ):
            assert resolve_output_format(mode, streams) is expected, f"{mode} row {row}"
            assert stdin_probe.isatty_calls == 0, f"{mode} row {row}"
            assert stdout_probe.isatty_calls == 1, f"{mode} row {row}"
            assert stderr_probe.isatty_calls == 0, f"{mode} row {row}"


def test_prompt_eligibility_matrix() -> None:
    for stdin_tty, stdout_tty, stderr_tty in product((False, True), repeat=3):
        stdin_probe = _ProbeStream(result=stdin_tty)
        stdout_probe = _ProbeStream(result=stdout_tty)
        stderr_probe = _ProbeStream(result=stderr_tty)
        streams = StreamSet(
            stdin=stdin_probe,
            stdout=stdout_probe,
            stderr=stderr_probe,
        )
        row = (stdin_tty, stdout_tty, stderr_tty)
        assert can_prompt_interactively(False, streams) is stdin_tty, (
            f"yes=False row {row}"
        )
        assert stdin_probe.isatty_calls == 1, f"yes=False row {row}"
        assert stdout_probe.isatty_calls == 0, f"yes=False row {row}"
        assert stderr_probe.isatty_calls == 0, f"yes=False row {row}"

        assert can_prompt_interactively(True, streams) is False, f"yes=True row {row}"
        assert stdin_probe.isatty_calls == 1, f"yes=True row {row}"
        assert stdout_probe.isatty_calls == 0, f"yes=True row {row}"
        assert stderr_probe.isatty_calls == 0, f"yes=True row {row}"

    for stderr_tty in (False, True):
        streams = _stream_set(
            stdin_tty=True,
            stdout_tty=False,
            stderr_tty=stderr_tty,
        )
        assert can_prompt_interactively(False, streams) is True, (
            "stdin TTY must remain eligible to confirm with non-TTY stdout "
            f"and stderr_tty={stderr_tty}"
        )


def test_resolution_probes_only_required_streams() -> None:
    def failing_probe(name: str) -> _ProbeStream:
        return _ProbeStream(error=AssertionError(f"{name} must not be probed"))

    for mode, expected in (
        (OutputMode.HUMAN, ResolvedFormat.HUMAN),
        (OutputMode.JSON, ResolvedFormat.JSON),
    ):
        stdin_probe = failing_probe("stdin")
        stdout_probe = failing_probe("stdout")
        stderr_probe = failing_probe("stderr")
        streams = StreamSet(stdin=stdin_probe, stdout=stdout_probe, stderr=stderr_probe)
        assert resolve_output_format(mode, streams) is expected
        assert stdin_probe.isatty_calls == 0
        assert stdout_probe.isatty_calls == 0
        assert stderr_probe.isatty_calls == 0

    stdin_probe = failing_probe("stdin")
    stdout_probe = failing_probe("stdout")
    stderr_probe = failing_probe("stderr")
    streams = StreamSet(stdin=stdin_probe, stdout=stdout_probe, stderr=stderr_probe)
    assert can_prompt_interactively(True, streams) is False
    assert stdin_probe.isatty_calls == 0
    assert stdout_probe.isatty_calls == 0
    assert stderr_probe.isatty_calls == 0

    for stdout_result, expected in (
        (True, ResolvedFormat.HUMAN),
        (False, ResolvedFormat.JSON),
    ):
        stdin_probe = failing_probe("stdin")
        stdout_probe = _ProbeStream(result=stdout_result)
        stderr_probe = failing_probe("stderr")
        streams = StreamSet(stdin=stdin_probe, stdout=stdout_probe, stderr=stderr_probe)
        assert resolve_output_format(OutputMode.AUTO, streams) is expected
        assert stdin_probe.isatty_calls == 0
        assert stdout_probe.isatty_calls == 1
        assert stderr_probe.isatty_calls == 0

    for stdin_result in (False, True):
        stdin_probe = _ProbeStream(result=stdin_result)
        stdout_probe = failing_probe("stdout")
        stderr_probe = failing_probe("stderr")
        streams = StreamSet(stdin=stdin_probe, stdout=stdout_probe, stderr=stderr_probe)
        assert can_prompt_interactively(False, streams) is stdin_result
        assert stdin_probe.isatty_calls == 1
        assert stdout_probe.isatty_calls == 0
        assert stderr_probe.isatty_calls == 0


def test_core_import_isolated_from_frameworks() -> None:
    code = """
import os
import sys
from pathlib import Path

import cliforge
import cliforge.core

assert sys.flags.isolated == 1, "child interpreter must run in isolated mode"
assert sys.flags.dont_write_bytecode == 1, "child interpreter must not write bytecode"

repository_root = Path(sys.argv[1])
expected_package = repository_root / "src" / "cliforge" / "__init__.py"
expected_core = repository_root / "src" / "cliforge" / "core.py"


def normalize(path: object) -> str:
    return os.path.normcase(str(Path(str(path)).resolve()))


assert cliforge.__file__ is not None, "cliforge must be imported from a file"
assert cliforge.core.__file__ is not None, "cliforge.core must be imported from a file"
assert normalize(cliforge.__file__) == normalize(expected_package), (
    f"cliforge imported from {cliforge.__file__!r}, expected {str(expected_package)!r}"
)
assert normalize(cliforge.core.__file__) == normalize(expected_core), (
    f"cliforge.core imported from {cliforge.core.__file__!r}, expected {str(expected_core)!r}"
)
assert cliforge.core.OutputMode.AUTO.value == "auto"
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
