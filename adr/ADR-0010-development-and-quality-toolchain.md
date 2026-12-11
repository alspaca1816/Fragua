# ADR-0010: Development and Quality Toolchain Selection

* **Status:** Accepted
* **Date:** 2026-12-08

## Context
CLIForge requires deterministic formatting, linting, strict static type checking, property-based testing, coverage reporting, and distribution validation (`Section 11`).

## Problem
Installing overlapping tools or running inconsistent flags across `AGENTS.md`, `ACCEPTANCE_CRITERIA.md`, and Task Cards (`M-6`) causes verification drift.

## Decision
Select one focused tool per responsibility and enforce identical commands everywhere:
1. **`uv`:** Environment and dependency management (`uv sync --dev`).
2. **`ruff`:** Single unified linter and formatter (`uv run ruff check src tests examples` and `uv run ruff format --check src tests examples`).
3. **`mypy` (`--strict`):** Static type verification (`uv run mypy --strict src tests examples`).
4. **`pytest` + `pytest-cov` + `hypothesis`:** Unit, integration, subprocess, golden-fixture, and property-based contract tests (`uv run pytest --cov=cliforge --cov-report=term-missing`).
5. **`build` + `twine`:** PEP 517 wheel/sdist generation and distribution metadata validation (`uv run python -m build && uv run twine check dist/*`).

All quality tools are scoped strictly to `[project.optional-dependencies] dev` and never leak into runtime dependencies.

## Alternatives Considered
* **Alternative A (`black` + `isort` + `flake8` + `pyright`):** Multi-tool stack.
* **Alternative B (Omit `hypothesis` property-based testing):** Rely solely on example-based unit tests.

## Reasons for Rejecting Alternatives
* **Alternative A** duplicates formatting/linting duties across four tools instead of `ruff`.
* **Alternative B** misses subtle edge cases in deterministic JSON serialization, secret redaction, and TTY state matrices.

## Consequences
* Fast, single-standard verification across all Task Cards and acceptance gates (`M-6`).

## Risks
* If `uv` is unavailable in an offline environment, standard `python -m pip install -e ".[dev]"` works identically via PEP 621 metadata.

## Implementation Implications
* Configured in `TC-001` (`pyproject.toml`).

## References
* `AGENTS.md` Section 7
* `docs/TESTING.md`