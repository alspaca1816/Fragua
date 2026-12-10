# ADR-0009: Packaging Layout, Build Backend, and Distribution Policy

* **Status:** Proposed
* **Date:** 2026-12-08

## Context
CLIForge must be delivered as a standalone, installable Python package producing valid `sdist` and `wheel` artifacts verified in a clean virtual environment (`Section 7`), while respecting owner-level release authorization (`OD-04`).

## Problem
Flat layouts allow tests to accidentally import from the working directory rather than the installed distribution, and premature PyPI publication violates project governance.

## Decision
1. Use the standard `src/cliforge/` layout with PEP 621 `pyproject.toml` and `hatchling` as the PEP 517 build backend.
2. Include `src/cliforge/py.typed` (PEP 561) so downstream consumers receive full static type checking.
3. Do not define a `[project.scripts]` standalone CLI executable in `v0.1`; CLIForge is a library embedded into host CLI apps.
4. Distribution name: `cliforge`; Python import package: `cliforge`; initial version: `0.1.0`. PyPI name reservation and publication are **deferred** until explicit post-`CP-6` owner authorization (`OD-04`).

## Alternatives Considered
* **Alternative A (Flat layout `cliforge/` at repo root with `setuptools`):** Traditional layout.
* **Alternative B (Reserve `cliforge` on PyPI immediately during `TC-001`):** Upload placeholder package.

## Reasons for Rejecting Alternatives
* **Alternative A** risks false-positive imports from the source tree during testing.
* **Alternative B** requires external PyPI credentials and conflicts with Section 19 non-publication boundaries unless explicitly approved by the owner (`OD-04`).

## Consequences
* Clean separation between source checkout, tests, examples, and built wheel/sdist distributions.

## Risks
* `cliforge` name could be claimed on PyPI before release; if so, `[project] name` in `pyproject.toml` can be adjusted at release time without changing internal Python imports.

## Implementation Implications
* Implemented in `TC-001` and verified in `TC-009`.

## References
* `docs/TESTING.md` Section 4
* Python Packaging User Guide: `https://packaging.python.org/en/latest/`