# ADR-0001: Core and Adapter Architectural Boundaries

* **Status:** Proposed
* **Date:** 2026-12-08

## Context
CLIForge must integrate with Typer `0.29.x` in `v0.1` (`FR-001`) while preserving a clean boundary for future Click or other CLI adapters (`BL-001`) without introducing an over-engineered plugin registry or depending on Typer's private `typer._click` internals (`C-1`).

## Problem
Coupling core modules directly to `typer` or external `click` imports creates two failures: (1) `isinstance(..., click.X)` fails against Typer `0.29.x`'s vendored `typer._click` objects, and (2) tight Typer coupling forces a rewrite when adding future adapters.

## Decision
1. **Framework-Independent Core Modules:** `core.py`, `output.py`, `errors.py`, `exit_codes.py`, `confirmation.py`, and `discovery.py` must have **zero top-level imports of `typer` or external `click`**.
2. **Structural Duck-Typing Protocols (`C-1`):** Define lightweight `typing.Protocol` interfaces (`CommandLike`, `GroupLike`, `ParameterLike`, `UsageErrorLike`, `ExitExceptionLike`) in `discovery.py` and `errors.py` so they operate seamlessly on Typer's vendored `typer._click` objects as well as future standalone `click` objects.
3. **Public Typer API Adapter (`cliforge.adapters.typer`):** Expose `CLIForge` (and convenience function `adapt_typer`) using supported public Typer APIs (`typer.Typer`, `typer.main.get_command`, `typer.Exit`, `typer.Abort`, `typer.BadParameter`).

## Alternatives Considered
* **Alternative A (Import private `typer._click` directly):** Couple `errors.py` and `discovery.py` to `typer._click`.
* **Alternative B (Add external `click` dependency):** Declare `click>=8.1.7` in `pyproject.toml`.
* **Alternative C (Dynamic entry-point plugin registry):** Build an abstract adapter factory framework.

## Reasons for Rejecting Alternatives
* **Alternative A** depends on private underscore APIs subject to patch breakage (`OD-03`).
* **Alternative B** fails `isinstance()` checks against vendored `typer._click` instances and adds a redundant dependency.
* **Alternative C** violates Section 8.1 minimalism rules.

## Consequences
* Core modules are 100% testable without importing Typer or Click, and `BL-001` (`cliforge.adapters.click`) can reuse `discovery.py` and `errors.py` unmodified.

## Risks
* Accidental `import typer` or `import click` creeping into core modules. Mitigated by `tests/test_architecture_boundaries.py`.

## Implementation Implications
* Enforced in `TC-001`, `TC-004`, `TC-006`, and `TC-007`.

## References
* `docs/ARCHITECTURE.md` Section 3
* `docs/COMPATIBILITY.md` Section 2