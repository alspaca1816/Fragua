"""Classify exceptions and prepare redacted error frames for injected stderr."""

from __future__ import annotations

import json
import os
import re
import traceback
from collections.abc import Mapping
from enum import StrEnum
from typing import ClassVar, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ValidationError

from cliforge.core import ResolvedFormat, StreamSet
from cliforge.exit_codes import RESERVED_EXIT_CODES, ExitCode

__all__ = [
    "AbortLike",
    "CLIForgeError",
    "ConfirmationRequiredError",
    "ErrorCode",
    "ErrorEnvelope",
    "ExitExceptionLike",
    "SecretRedactor",
    "UnsupportedOutputError",
    "UsageErrorLike",
    "UserCancelledError",
    "emit_error",
    "map_exception_to_envelope",
]


class ErrorCode(StrEnum):
    USAGE_ERROR = "USAGE_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    USER_CANCELLED = "USER_CANCELLED"
    CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"
    OUTPUT_VALIDATION_ERROR = "OUTPUT_VALIDATION_ERROR"
    OUTPUT_SERIALIZATION_ERROR = "OUTPUT_SERIALIZATION_ERROR"
    UNSUPPORTED_OUTPUT_FORMAT = "UNSUPPORTED_OUTPUT_FORMAT"
    COMMAND_ERROR = "COMMAND_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    INTERRUPTED = "INTERRUPTED"


_Category = Literal[
    "usage",
    "validation",
    "cancellation",
    "confirmation",
    "output",
    "unsupported",
    "execution",
    "internal",
]


class CLIForgeError(Exception):
    error_code: ClassVar[ErrorCode] = ErrorCode.COMMAND_ERROR
    exit_code: ClassVar[ExitCode] = ExitCode.COMMAND_ERROR
    category: ClassVar[_Category] = "execution"

    def __init__(
        self,
        message: str = "Command failed.",
        *,
        details: Mapping[str, object] | None = None,
    ) -> None:
        super().__init__(SecretRedactor().text(message))
        self.details = dict(details or {})


class ConfirmationRequiredError(CLIForgeError):
    error_code = ErrorCode.CONFIRMATION_REQUIRED
    exit_code = ExitCode.CONFIRMATION_REQUIRED
    category = "confirmation"


class UserCancelledError(CLIForgeError):
    error_code = ErrorCode.USER_CANCELLED
    exit_code = ExitCode.USER_CANCELLED
    category = "cancellation"


class UnsupportedOutputError(CLIForgeError):
    error_code = ErrorCode.UNSUPPORTED_OUTPUT_FORMAT
    exit_code = ExitCode.UNSUPPORTED_OUTPUT
    category = "unsupported"


class _ErrorBody(BaseModel):
    code: ErrorCode
    category: _Category
    message: str
    exit_code: int
    command: str | None
    details: dict[str, object]


class ErrorEnvelope(BaseModel):
    protocol_version: Literal["1.0"] = "1.0"
    kind: Literal["error"] = "error"
    ok: Literal[False] = False
    error: _ErrorBody


class SecretRedactor:
    """Per-operation snapshot; literal matches, longest at each position first."""

    _sensitive = re.compile(
        "KEY|SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL|AUTH|PRIVATE|DSN", re.IGNORECASE
    )
    _auth = re.compile(r"\b(Bearer|Basic)([ \t]+)([^\s,;\x22\x27]+)", re.IGNORECASE)

    def __init__(self) -> None:
        values = {
            v
            for k, v in os.environ.items()
            if len(v) >= 6 and self._sensitive.search(k)
        }
        self._values = sorted(values, key=lambda v: (-len(v), v))

    def text(self, value: str) -> str:
        spans: list[tuple[int, int]] = []
        for secret in self._values:
            start = value.find(secret)
            while start != -1:
                spans.append((start, start + len(secret)))
                start = value.find(secret, start + 1)
        for match in self._auth.finditer(value):
            spans.append(match.span(3))
        if not spans:
            return value
        spans.sort()
        merged: list[tuple[int, int]] = []
        for start, end in spans:
            if merged and start < merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        parts: list[str] = []
        cursor = 0
        for start, end in merged:
            parts.append(value[cursor:start])
            parts.append("[REDACTED]")
            cursor = end
        parts.append(value[cursor:])
        return "".join(parts)

    def details(self, values: Mapping[str, object]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in values.items():
            if not isinstance(key, str):
                raise TypeError("Detail keys must be strings.")
            result[self.text(key)] = self._value(value)
        return result

    def _value(self, value: object) -> object:
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, Mapping):
            return self.details(value)
        if isinstance(value, (list, tuple)):
            return [self._value(item) for item in value]
        if value is None or isinstance(value, (int, float, bool)):
            # A credential supplied as a JSON number must not escape string matching.
            raw = str(value)
            safe = self.text(raw)
            return safe if safe != raw else value
        raise TypeError("Unsupported structured error detail.")


@runtime_checkable
class UsageErrorLike(Protocol):
    exit_code: int
    ctx: object
    message: str

    def format_message(self) -> str: ...


@runtime_checkable
class ExitExceptionLike(Protocol):
    exit_code: int


@runtime_checkable
class AbortLike(Protocol):
    # Typer Abort has only the inherited exception args; also require the
    # RuntimeError marker name in its MRO (see _classify).
    args: tuple[object, ...]


def _validation_details(
    exc: ValidationError, fields: frozenset[str] = frozenset()
) -> dict[str, object]:
    rows = []
    for item in exc.errors(
        include_input=False, include_context=False, include_url=False
    ):
        # Custom validator messages can interpolate arbitrary rejected input.
        message = {
            "int_type": "Input should be a valid integer",
            "missing": "Field required",
        }.get(item["type"], "Invalid value")
        # A location may contain a rejected mapping key or even its repr.
        # Only a declared field (when available) and numeric indexes are safe.
        loc = [
            part
            if isinstance(part, int) or (index == 0 and part in fields)
            else "[field]"
            for index, part in enumerate(item["loc"])
        ]
        rows.append({"loc": loc, "type": item["type"], "msg": message})
    return {"model": exc.title, "validation_errors": rows}


def _classify(exc: BaseException, command: str | None) -> _ErrorBody | None:
    def body(
        code: ErrorCode,
        category: _Category,
        status: int,
        message: str,
        details: dict[str, object] | None = None,
    ) -> _ErrorBody:
        return _ErrorBody(
            code=code,
            category=category,
            exit_code=status,
            message=message,
            command=command,
            details=details or {},
        )

    if isinstance(exc, CLIForgeError):
        message, details = str(exc), exc.details.copy()
        if exc.error_code is ErrorCode.OUTPUT_VALIDATION_ERROR and isinstance(
            exc.__cause__, ValidationError
        ):
            if "validation_errors" not in details:
                details.update(_validation_details(exc.__cause__))
            if command is not None:
                message = f"Command '{command}' returned data that failed output contract validation."
        return body(exc.error_code, exc.category, exc.exit_code, message, details)
    if isinstance(exc, KeyboardInterrupt):
        return body(
            ErrorCode.INTERRUPTED, "cancellation", ExitCode.INTERRUPTED, "Interrupted."
        )
    if isinstance(exc, ValidationError):
        return body(
            ErrorCode.VALIDATION_ERROR,
            "validation",
            ExitCode.USAGE_ERROR,
            "Parameter validation failed.",
            _validation_details(exc),
        )
    if (
        isinstance(exc, UsageErrorLike)
        and exc.exit_code == 2
        and callable(exc.format_message)
    ):
        if hasattr(exc, "param") and hasattr(exc, "param_hint"):
            return body(
                ErrorCode.VALIDATION_ERROR,
                "validation",
                ExitCode.USAGE_ERROR,
                "Invalid command parameter.",
            )
        return body(
            ErrorCode.USAGE_ERROR,
            "usage",
            ExitCode.USAGE_ERROR,
            "Invalid command usage.",
        )
    names = {base.__name__ for base in type(exc).__mro__}
    if (
        isinstance(exc, RuntimeError)
        and "Abort" in names
        and isinstance(exc, AbortLike)
    ):
        return body(
            ErrorCode.USER_CANCELLED,
            "cancellation",
            ExitCode.USER_CANCELLED,
            "Operation cancelled.",
        )
    if "Exit" in names and isinstance(exc, ExitExceptionLike):
        n = exc.exit_code
        if isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= 255:
            n = int(n)
            if n == 0:
                return None
            details = {} if n == 1 else {"host_exit_code": n}
            if n in RESERVED_EXIT_CODES:
                details["remapped_from_reserved"] = True
                n = ExitCode.COMMAND_ERROR
            return body(
                ErrorCode.COMMAND_ERROR, "execution", n, "Command failed.", details
            )
    return body(
        ErrorCode.INTERNAL_ERROR,
        "internal",
        ExitCode.INTERNAL_ERROR,
        "Internal command error.",
    )


def _sanitize(body: _ErrorBody) -> ErrorEnvelope:
    redact = SecretRedactor()
    return ErrorEnvelope(
        error=body.model_copy(
            update={
                "message": redact.text(body.message),
                "command": redact.text(body.command) if body.command else body.command,
                "details": redact.details(body.details),
            }
        )
    )


def map_exception_to_envelope(
    exc: BaseException, *, command: str | None = None, debug: bool = False
) -> ErrorEnvelope | None:
    """Return a sanitized failure, or None for a successful host exit."""
    body = _classify(exc, command)
    if body is None:
        return None
    body.details.pop("traceback", None)
    if debug:
        # Frame locations only: no locals, source code, rejected input, or raw
        # exception/cause text. Apply the same redaction as other details.
        frames = traceback.walk_tb(exc.__traceback__)
        body.details["traceback"] = "\n".join(
            [
                "Traceback (most recent call last):",
                *(
                    f"{frame.f_code.co_filename}:{line} in {frame.f_code.co_name}"
                    for frame, line in frames
                ),
                type(exc).__name__,
            ]
        )
    return _sanitize(body)


def emit_error(
    envelope: ErrorEnvelope, *, output_format: ResolvedFormat, streams: StreamSet
) -> None:
    """Prepare one complete frame before touching the caller's stderr."""
    safe = _sanitize(envelope.error)
    if output_format is ResolvedFormat.JSON:
        text = json.dumps(
            safe.model_dump(),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    elif output_format is ResolvedFormat.HUMAN:
        message = SecretRedactor().text(
            " ".join(safe.error.message.splitlines()).rstrip()
        )
        text = f"Error [{safe.error.code}]: {message}"
    else:
        raise TypeError("output_format must be a ResolvedFormat")
    try:
        streams.stderr.write(text + "\n")
        streams.stderr.flush()
    except BrokenPipeError:
        return
