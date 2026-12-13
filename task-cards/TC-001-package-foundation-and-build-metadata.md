# Task Card: TC-001

## 1. Identification
* **Task ID:** `TC-001`
* **Title:** Package Foundation, Build Metadata, Lazy Export Scaffold, and Typer Smoke Fixture
* **Priority:** P0 (Blocker)
* **Target Checkpoint:** `CP-03` (Package Foundation)
* **Status:** `OWNER-AUTHORIZED — DOCUMENTATION LANDING VERIFIED; READY FOR BUILDER KICKOFF` *(`CP-02` closure and `CP-03` / `TC-001` were approved by the project owner on 2026-12-13 `[OWNER-APPROVED]`; the documentation landing was verified at `1317243ebe7899174a714a7b507ac69b317433fd`. The approved builder kickoff has not yet been issued, and implementation has not started.)*

## 2. Purpose
* **Objective:** Execute live `CP-0` runtime verification (`ENV-01`), scaffold the installable `CLIForge` package (`src/cliforge/`), configure PEP 621 `pyproject.toml` and strict quality tools (`ruff`, `mypy --strict`, `pytest`), implement the PEP 562 `__getattr__` lazy-export foundation in `src/cliforge/__init__.py`, verify root import isolation (`AC-PKG-03a`), and execute a basic Typer integration smoke fixture (`tests/test_typer_smoke.py`) to satisfy all `CP-03` exit criteria.
* **Requirements Covered:** `PKG-001`, `CMP-001`, `NFR-001` (`AC-PKG-03a` `CP-03` root check), `FR-001` (`CP-03` Typer smoke fixture)
* **Related ADRs / Decisions:** `ADR-0001` (`Accepted`), `ADR-0003` (`Accepted`), `ADR-0009` (`Accepted`), `ADR-0010` (`Accepted`), `OD-03` Option A (`[OWNER-RATIFIED]`), `OD-04` Option A (`[OWNER-RATIFIED]`)

## 3. Target Areas & File Ownership (`F-08`)
* **Target Areas (Create):**
  * `pyproject.toml`
  * `README.md` (initial package stub; finalized in `TC-009`)
  * `src/cliforge/_version.py`
  * `src/cliforge/py.typed`
  * `src/cliforge/__init__.py` (initializer: `__version__`, `__all__ = ["__version__"]`, and PEP 562 `__getattr__` lazy-export mechanism)
  * `src/cliforge/adapters/__init__.py`
  * `tests/__init__.py`
  * `tests/test_package_foundation.py`
  * `tests/test_typer_smoke.py`
* **Out of Scope:** Implementing `core.py` (`TC-002`), `CLIForge` adapter (`TC-006`), or PyPI publishing (`OD-04`).

## 4. Dependencies
* **Predecessor Task Cards:** None (Root task; `CP-02` closure and `CP-03` / `TC-001` are `[OWNER-APPROVED]` as of 2026-12-13. The documentation landing is verified at `1317243ebe7899174a714a7b507ac69b317433fd` (project-owner verification, 2026-12-13). Implementation begins only after the approved builder kickoff, followed by Step 1 `ENV-01` runtime check).

## 5. Acceptance Criteria
1. **Given** the local builder environment (`ENV-01`), **When** `python --version` executes, **Then** Python `>=3.11` is confirmed and logged in the `CP-03` evidence report (`AC-PKG-01`).
2. **Given** `pyproject.toml`, **When** parsed as TOML, **Then** `project.name == "cliforge"`, `requires-python == ">=3.11"`, `build-backend == "hatchling.build"`, `dependencies` contains only `pydantic>=2.5.3,<3.0.0` and `typer>=0.29.2,<1.0.0`, and `[project.scripts]` is absent (`AC-PKG-01`).
3. **Given** a fresh Python subprocess executing `import cliforge`, **When** `sys.modules` is inspected, **Then** `cliforge.__version__ == "0.1.0"`, PEP 562 `__getattr__` is defined, and neither `"typer"` nor `"click"` is loaded (`AC-PKG-02`, `AC-PKG-03a`).
4. **Given** `tests/test_typer_smoke.py`, **When** `uv run pytest tests/test_typer_smoke.py` executes, **Then** a basic `typer.Typer()` app executes a command via `CliRunner` and exits `0`.
5. **Given** a shell at the repository root before `examples/` exists, **When** Phase 1 quality gates (`src tests`) and `python -m build && twine check dist/*` run, **Then** all exit `0` (`AC-PKG-04`, `AC-DIST-01`, `AC-DIST-02`, `AC-DIST-04`).

## 6. Validation Commands (Phase 1 — `F-10`)
* **Operational note (TC-001; non-normative):** At execution time, follow the phase-aware command guidance in `AGENTS.md` §4 when selecting operational commands. ADR-0010's literal command strings remain part of the accepted decision record and should not be copied verbatim where they conflict with the applicable phase-aware instructions. This note clarifies TC-001 execution only; it does not amend or reopen ADR-0010.

```bash
python --version
uv sync --dev
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest --cov=cliforge --cov-report=term-missing
uv run python -m build && uv run twine check dist/*
```
