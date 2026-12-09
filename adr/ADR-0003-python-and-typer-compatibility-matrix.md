# ADR-0003: Python, Typer, and Pydantic Compatibility Matrix

* **Status:** Accepted
* **Date:** 2026-12-08

## Context
Per Typer official release notes (`https://typer.tiangolo.com/release-notes/`), Typer `0.29.0` (2026-11-09) introduced Pydantic-based parameter validation requiring `pydantic >= 2.5.3`, Typer `0.29.2` dropped Python `3.10` support, and Typer `0.29.3` (2026-12-07) is the latest release. Typer `0.29.x` vendors Click internally (`typer._click`).

## Problem
CLIForge must define clean runtime and framework version bounds without duplicating Typer's Pydantic parameter validation, introducing an unnecessary external `click` dependency (`C-1`), or artificially blocking newer Python `3.14`/`3.15` interpreters (`M-3`).

## Decision
1. Declare `requires-python = ">=3.11"` in `pyproject.toml` (no `<3.14` upper cap). Document Python `3.11`–`3.13` as the tested target baseline and Python `3.14`–`3.15` as forward-compatible (untested until CI expansion).
2. Declare runtime dependencies `pydantic>=2.5.3,<3.0.0` and `typer>=0.29.2,<1.0.0` only; do **not** declare standalone `click`.
3. Emit a runtime `UserWarning` in `CLIForge` if instantiated under unsupported Typer/Pydantic versions.

## Alternatives Considered
* **Alternative A (Cap Python at `<3.14`):** Restrict `requires-python = ">=3.11,<3.14"`.
* **Alternative B (Support Python 3.10 via `typer<0.29.2`):** Pin older Typer releases.
* **Alternative C (Declare `click>=8.1.7` explicitly):** Add standalone Click to dependencies.

## Reasons for Rejecting Alternatives
* **Alternative A** violates PyPA packaging guidance against upper-capping Python versions.
* **Alternative B** prevents host apps from using Typer `0.29.2+` and forces maintaining dual parameter-validation behaviors.
* **Alternative C** is redundant because Typer `0.29.x` vendors Click (`typer._click`).

## Consequences
* Clean alignment with Typer `0.29.2+` and Python `3.11+` (`StrEnum`, `tomllib`).

## Risks
* Future Typer `0.30.0` changes to `typer.main.get_command`. Mitigated by `<1.0.0` bound and adapter isolation.

## Implementation Implications
* Configured in `TC-001` (`pyproject.toml`) and verified in `TC-009`.

## References
* `docs/COMPATIBILITY.md`
* Typer Release Notes: `https://typer.tiangolo.com/release-notes/`