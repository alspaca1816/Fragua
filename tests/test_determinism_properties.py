"""AC-TEST-02 — bounded Hypothesis properties for determinism, redaction, TTY."""

from __future__ import annotations

import io
from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, TextIO, cast
from uuid import UUID

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import BaseModel

from cliforge.core import (
    OutputMode,
    ResolvedFormat,
    StreamSet,
    is_stream_tty,
    resolve_output_format,
)
from cliforge.errors import SecretRedactor
from cliforge.output import OutputContract, render_command_output
from cliforge.testing import (
    StreamHarness,
    assert_json_result,
    assert_no_raw_ansi,
)

# Explicitly bounded, non-finite-free strategies.
_TEXT_ALPHABET = st.characters(blacklist_categories=["Cs"])
_TEXT = st.text(alphabet=_TEXT_ALPHABET, max_size=200)
_INT64 = st.integers(min_value=-(2**63), max_value=2**63 - 1)
_FINITE_FLOAT = st.floats(
    min_value=-1e9, max_value=1e9, allow_nan=False, allow_infinity=False
)
_DECIMAL = st.decimals(
    min_value=Decimal(-1000000000),
    max_value=Decimal(1000000000),
    allow_nan=False,
    allow_infinity=False,
    places=4,
)
_UTC_DATETIME = st.datetimes(
    min_value=datetime(2000, 1, 1),
    max_value=datetime(2100, 1, 1),
    timezones=st.just(UTC),
)
_UUID = st.uuids()

# Safe ASCII token alphabet: realistic Base64 credentials without delimiters.
_TOKEN_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/="
_TOKEN = st.text(alphabet=_TOKEN_ALPHABET, min_size=1, max_size=64)
_SAFE_NOISE = st.text(alphabet="abcdefghijklmnopqrstuvwxyz .", max_size=80)
_AUTH_PREFIX = st.sampled_from(["Bearer ", "Basic "])


class _State(Enum):
    ACTIVE = "active"
    PAUSED = "paused"


class _Leaf(BaseModel):
    label: str
    amount: Decimal
    when: datetime
    identifier: UUID
    state: _State
    note: str | None
    ratio: float
    count: int


class _Nested(BaseModel):
    leaf: _Leaf
    tags: tuple[str, ...]
    extra: dict[str, str]


class _Root(BaseModel):
    name: str
    nested: _Nested
    children: tuple[_Nested, ...]
    optional_nested: _Nested | None


_LEAF_STRATEGY = st.builds(
    _Leaf,
    label=st.one_of(st.just("\x1b[31m"), _TEXT),
    amount=_DECIMAL,
    when=_UTC_DATETIME,
    identifier=_UUID,
    state=st.sampled_from(_State),
    note=st.one_of(st.none(), _TEXT),
    ratio=_FINITE_FLOAT,
    count=_INT64,
)
_NESTED_STRATEGY = st.builds(
    _Nested,
    leaf=_LEAF_STRATEGY,
    tags=st.lists(_TEXT, max_size=4).map(tuple),
    extra=st.dictionaries(_TEXT, _TEXT, max_size=4),
)
_ROOT_STRATEGY = st.builds(
    _Root,
    name=_TEXT,
    nested=_NESTED_STRATEGY,
    children=st.lists(_NESTED_STRATEGY, max_size=2).map(tuple),
    optional_nested=st.one_of(st.none(), _NESTED_STRATEGY),
)
_CONTRACT = OutputContract(output_model=_Root)


class _TtyStream:
    """Duck-typed stream with a controlled ``isatty()`` result."""

    def __init__(self, tty: bool) -> None:
        self._tty = tty

    def isatty(self) -> bool:
        return self._tty


def _render(model: _Root) -> tuple[bytes, dict[str, Any]]:
    harness = StreamHarness()
    render_command_output(
        model,
        output_contract=_CONTRACT,
        command="report",
        output_format=ResolvedFormat.JSON,
        streams=harness.streams,
    )
    return harness.stdout_bytes, assert_json_result(
        harness.stdout_bytes, command="report"
    )


@settings(max_examples=100)
@given(model=_ROOT_STRATEGY)
def test_p_det_repeated_serialization_is_byte_identical(model: _Root) -> None:
    first, first_envelope = _render(model)
    second, second_envelope = _render(model)
    assert first == second
    assert first_envelope == second_envelope
    assert_no_raw_ansi(first)
    payload = model.model_dump_json()
    if "\x1b" in payload or "\\u001b" in payload:
        assert b"\x1b" not in first
        assert b"\\u001b" in first
    assert first.endswith(b"\n") and b"\r" not in first


@settings(max_examples=100)
@given(token=_TOKEN, prefix=_AUTH_PREFIX, noise=_SAFE_NOISE)
def test_p_red_token_absence_and_idempotence(
    token: str, prefix: str, noise: str
) -> None:
    message = f"{noise} {prefix}{token} {noise}"
    redactor = SecretRedactor()
    redacted = redactor.text(message)
    assert f"{prefix}{token}" not in redacted
    assert "[REDACTED]" in redacted
    assert redactor.text(redacted) == redacted
    assert noise.strip() in redacted


@settings(max_examples=100)
@given(value=st.text(alphabet=_TOKEN_ALPHABET, min_size=6, max_size=64))
def test_p_red_test_owned_env_value_scrubbed(value: str) -> None:
    patch = pytest.MonkeyPatch()
    try:
        patch.setenv("CLIFORGE_TEST_SECRET_TOKEN", value)
        redactor = SecretRedactor()
        redacted = redactor.text(f"credential={value}")
        assert value not in redacted
        assert "[REDACTED]" in redacted
        assert redactor.text(redacted) == redacted
    finally:
        patch.undo()


_TTY_STATES = (False, True)
_MODES = (OutputMode.AUTO, OutputMode.HUMAN, OutputMode.JSON)
_TTY_COMBOS: list[tuple[bool, bool, bool, OutputMode]] = [
    (stdin_tty, stdout_tty, stderr_tty, mode)
    for stdin_tty in _TTY_STATES
    for stdout_tty in _TTY_STATES
    for stderr_tty in _TTY_STATES
    for mode in _MODES
]
assert len(_TTY_COMBOS) == 24


def _expected_format(stdout_tty: bool, mode: OutputMode) -> ResolvedFormat:
    if mode is OutputMode.HUMAN:
        return ResolvedFormat.HUMAN
    if mode is OutputMode.JSON:
        return ResolvedFormat.JSON
    return ResolvedFormat.HUMAN if stdout_tty else ResolvedFormat.JSON


def _check_tty_combo(combo: tuple[bool, bool, bool, OutputMode]) -> None:
    stdin_tty, stdout_tty, stderr_tty, mode = combo
    streams = StreamSet(
        stdin=cast(TextIO, _TtyStream(stdin_tty)),
        stdout=cast(TextIO, _TtyStream(stdout_tty)),
        stderr=cast(TextIO, _TtyStream(stderr_tty)),
    )
    assert is_stream_tty(streams.stdin) is stdin_tty
    assert is_stream_tty(streams.stdout) is stdout_tty
    assert is_stream_tty(streams.stderr) is stderr_tty
    assert resolve_output_format(mode, streams) is _expected_format(stdout_tty, mode)


@pytest.mark.parametrize("combo", _TTY_COMBOS)
def test_p_tty_exhaustive_24_combinations(
    combo: tuple[bool, bool, bool, OutputMode],
) -> None:
    _check_tty_combo(combo)


@settings(max_examples=100)
@given(combo=st.sampled_from(_TTY_COMBOS))
def test_p_tty_property_over_full_domain(
    combo: tuple[bool, bool, bool, OutputMode],
) -> None:
    _check_tty_combo(combo)


def test_ac_core_05_closed_and_custom_stream_behavior() -> None:
    closed = io.StringIO()
    closed.close()
    assert is_stream_tty(closed) is False

    class _NoIsatty:
        pass

    class _RaisingIsatty:
        def isatty(self) -> bool:
            raise ValueError("closed stream")

    assert is_stream_tty(_NoIsatty()) is False
    assert is_stream_tty(_RaisingIsatty()) is False
