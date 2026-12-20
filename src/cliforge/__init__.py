"""CLIForge package root."""

from __future__ import annotations

import importlib
from typing import Any

from ._version import __version__

__all__ = ["__version__"]

_LAZY_EXPORTS: dict[str, str] = {}


def __getattr__(name: str) -> Any:
    """Resolve lazy public exports through the PEP 562 registry.

    The registry is intentionally empty at CP-03. Future public exports are
    added by their owning task cards, and unknown attributes fail with the
    normal module ``AttributeError`` behavior.
    """
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, _, attribute_name = target.partition(":")
    return getattr(importlib.import_module(module_name), attribute_name)
