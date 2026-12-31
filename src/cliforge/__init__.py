"""CLIForge package root."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

from ._version import __version__
from .confirmation import ConfirmationSpec, enforce_confirmation
from .core import (
    ExecutionConfig,
    OutputMode,
    ResolvedFormat,
    StreamSet,
    can_prompt_interactively,
    is_stream_tty,
    resolve_output_format,
)
from .discovery import (
    CommandDescriptor,
    DiscoveryDocument,
    ParameterDescriptor,
    discover_commands,
)
from .errors import (
    AbortLike,
    CLIForgeError,
    ConfirmationRequiredError,
    ErrorCode,
    ErrorEnvelope,
    ExitExceptionLike,
    SecretRedactor,
    UnsupportedOutputError,
    UsageErrorLike,
    UserCancelledError,
    emit_error,
    map_exception_to_envelope,
)
from .exit_codes import RESERVED_EXIT_CODES, ExitCode
from .output import (
    HumanRenderer,
    OutputContract,
    OutputSerializationError,
    OutputValidationError,
    render_command_output,
)
from .testing import (
    StreamHarness,
    assert_clean_error_streams,
    assert_discovery_document,
    assert_json_error,
    assert_json_result,
    assert_no_raw_ansi,
)

__all__ = [  # noqa: RUF022
    "__version__",
    "AbortLike",
    "CLIForge",
    "CLIForgeConfigurationError",
    "CLIForgeError",
    "CommandDescriptor",
    "ConfirmationRequiredError",
    "ConfirmationSpec",
    "DiscoveryDocument",
    "ErrorCode",
    "ErrorEnvelope",
    "ExecutionConfig",
    "ExitCode",
    "ExitExceptionLike",
    "HumanRenderer",
    "OutputContract",
    "OutputMode",
    "OutputSerializationError",
    "OutputValidationError",
    "ParameterDescriptor",
    "RESERVED_EXIT_CODES",
    "ResolvedFormat",
    "SecretRedactor",
    "StreamHarness",
    "StreamSet",
    "UnsupportedOutputError",
    "UsageErrorLike",
    "UserCancelledError",
    "adapt_typer",
    "assert_clean_error_streams",
    "assert_discovery_document",
    "assert_json_error",
    "assert_json_result",
    "assert_no_raw_ansi",
    "can_prompt_interactively",
    "discover_commands",
    "emit_error",
    "enforce_confirmation",
    "is_stream_tty",
    "map_exception_to_envelope",
    "render_command_output",
    "resolve_output_format",
]

_LAZY_EXPORTS: dict[str, str] = {
    "CLIForge": "cliforge.adapters.typer:CLIForge",
    "CLIForgeConfigurationError": "cliforge.adapters.typer:CLIForgeConfigurationError",
    "adapt_typer": "cliforge.adapters.typer:adapt_typer",
}

if TYPE_CHECKING:
    from .adapters.typer import CLIForge, CLIForgeConfigurationError, adapt_typer


def __getattr__(name: str) -> Any:
    """Resolve lazy public exports through the PEP 562 registry.

    The registry contains only adapter symbols; core exports are eager and
    framework-independent. Unknown attributes fail with the normal module
    ``AttributeError`` behavior.
    """
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, _, attribute_name = target.partition(":")
    return getattr(importlib.import_module(module_name), attribute_name)
