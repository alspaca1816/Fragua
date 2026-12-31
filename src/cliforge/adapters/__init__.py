"""Typer adapter package with lazy PEP 562 exports."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

__all__ = ["CLIForge", "CLIForgeConfigurationError", "adapt_typer"]

_LAZY_EXPORTS: dict[str, str] = {
    "CLIForge": "cliforge.adapters.typer:CLIForge",
    "CLIForgeConfigurationError": "cliforge.adapters.typer:CLIForgeConfigurationError",
    "adapt_typer": "cliforge.adapters.typer:adapt_typer",
}

if TYPE_CHECKING:
    from .typer import CLIForge, CLIForgeConfigurationError, adapt_typer


def __getattr__(name: str) -> Any:
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, _, attribute_name = target.partition(":")
    return getattr(importlib.import_module(module_name), attribute_name)
