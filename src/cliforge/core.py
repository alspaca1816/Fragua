"""Framework-independent stream, execution configuration, and TTY policy core."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TextIO

__all__ = [
    "ExecutionConfig",
    "OutputMode",
    "ResolvedFormat",
    "StreamSet",
    "can_prompt_interactively",
    "is_stream_tty",
    "resolve_output_format",
]


def _current_stdin() -> TextIO:
    return sys.stdin


def _current_stdout() -> TextIO:
    return sys.stdout


def _current_stderr() -> TextIO:
    return sys.stderr


@dataclass(frozen=True, kw_only=True)
class StreamSet:
    """Injectable stream references bound independently at construction time."""

    stdin: TextIO = field(default_factory=_current_stdin)
    stdout: TextIO = field(default_factory=_current_stdout)
    stderr: TextIO = field(default_factory=_current_stderr)


def is_stream_tty(stream: object) -> bool:
    """Return True only when the supplied stream reports literal TTY True."""

    try:
        isatty = getattr(stream, "isatty", None)
    except (ValueError, OSError):
        return False
    if not callable(isatty):
        return False
    try:
        result = isatty()
    except (ValueError, OSError):
        return False
    return result is True


class OutputMode(StrEnum):
    """Requested output mode supplied by callers."""

    AUTO = "auto"
    HUMAN = "human"
    JSON = "json"


class ResolvedFormat(StrEnum):
    """Concrete output format resolved for a given execution."""

    HUMAN = "human"
    JSON = "json"


@dataclass(frozen=True, kw_only=True)
class ExecutionConfig:
    """Immutable execution configuration for output mode, bypass, and debug."""

    output_mode: OutputMode = OutputMode.AUTO
    yes: bool = False
    debug: bool = False


def resolve_output_format(mode: OutputMode, streams: StreamSet) -> ResolvedFormat:
    """Resolve the concrete output format without inspecting unneeded streams."""

    if not isinstance(mode, OutputMode):
        raise TypeError(f"mode must be an OutputMode, got {type(mode).__name__}")
    if mode is OutputMode.HUMAN:
        return ResolvedFormat.HUMAN
    if mode is OutputMode.JSON:
        return ResolvedFormat.JSON
    if is_stream_tty(streams.stdout):
        return ResolvedFormat.HUMAN
    return ResolvedFormat.JSON


def can_prompt_interactively(yes: bool, streams: StreamSet) -> bool:
    """Return whether an interactive confirmation prompt is eligible to run."""

    if yes:
        return False
    return is_stream_tty(streams.stdin)
