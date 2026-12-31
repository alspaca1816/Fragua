"""Framework-independent explicit confirmation protocol and bypass policy."""

from __future__ import annotations

from dataclasses import dataclass

from cliforge.core import StreamSet, is_stream_tty
from cliforge.errors import ConfirmationRequiredError, UserCancelledError

__all__ = ["ConfirmationSpec", "enforce_confirmation"]


@dataclass(frozen=True, kw_only=True)
class ConfirmationSpec:
    """Declarative confirmation policy attached to a command."""

    prompt: str
    required: bool = True


def enforce_confirmation(
    command: str,
    spec: ConfirmationSpec,
    yes: bool,
    streams: StreamSet,
) -> None:
    """Allow execution or raise the accepted confirmation/cancellation error."""
    if not spec.required:
        return
    if yes:
        return
    if not is_stream_tty(streams.stdin):
        raise ConfirmationRequiredError(
            f"Operation '{command}' requires explicit confirmation. "
            "Re-run with --yes in non-interactive mode.",
            details={"operation": command, "requires_yes": True},
        )

    streams.stderr.write(f"{spec.prompt} [y/N]: ")
    streams.stderr.flush()
    response = streams.stdin.readline()
    if response.strip().lower() not in {"y", "yes"}:
        raise UserCancelledError("Operation cancelled.")
