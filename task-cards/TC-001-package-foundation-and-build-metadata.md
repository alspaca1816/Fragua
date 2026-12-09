# Task Card: TC-001

## Metadata
* **Task ID:** `TC-001`
* **Title:** Package Foundation and Build Metadata
* **Priority:** P0 (Blocker)
* **Status:** Pending CP-1/CP-2 Approval
* **Dependencies:** None (`CP-0` runtime environment check executes as Step 1)
* **Related Requirements:** `PKG-001`, `CMP-001`, `NFR-001`
* **Related ADRs:** `ADR-0001`, `ADR-0003`, `ADR-0009`, `ADR-0010`

## 1. Objective
Complete live `CP-0` runtime environment verification and establish the installable `CLIForge` package skeleton (`src/cliforge/`), PEP 621 `pyproject.toml`, strict quality tool configurations (`ruff`, `mypy --strict`, `pytest`), and architecture-boundary smoke tests (`CP-3`).

## 2. Context
CLIForge is a greenfield standalone Python library (`cliforge`) using `hatchling` and the `src/` layout (`ADR-0009`). Runtime dependencies are strictly `pydantic>=2.5.3,<3.0.0` and `typer>=0.29.2,<1.0.0` on Python `>=3.11` (`ADR-0003`). Core modules must never import `typer` or standalone `click` at module top level (`ADR-0001`).

## 3. Target Areas
Create the following files under `CLIForge/`:
* `CLIForge/pyproject.toml`
* `CLIForge/README.md`
* `CLIForge/src/cliforge/__init__.py`
* `CLIForge/src/cliforge/_version.py`
* `CLIForge/src/cliforge/py.typed`
* `CLIForge/src/cliforge/adapters/__init__.py`
* `CLIForge/tests/__init__.py`
* `CLIForge/tests/test_package_foundation.py`

## 4. Constraints
* Do **not** declare standalone `click` in `pyproject.toml` dependencies (`ADR-0003` / `C-1`).
* Do **not** create a `[project.scripts]` executable entrypoint (`ADR-0009`).
* Do **not** import `typer` or `click` inside `src/cliforge/__init__.py` or `_version.py`. (This constraint is permanent and survives `TC-001`: later task cards must preserve it — `TC-006` re-exports the adapter symbols `CLIForge` / `adapt_typer` from `__init__.py` **lazily** via a PEP 562 module-level `__getattr__`, never via a top-level import of `cliforge.adapters.typer`.)
* Do **not** implement business logic belonging to `TC-002` through `TC-008`.
* Do **not** modify any files outside `CLIForge/`.

## 5. Acceptance Criteria
1. Live Python version (`>=3.11`) and installed `typer` / `pydantic` versions are recorded in the `CP-0` baseline log.
2. `CLIForge/pyproject.toml` defines `name = "cliforge"`, `requires-python = ">=3.11"`, `build-backend = "hatchling.build"`, runtime dependencies `pydantic>=2.5.3,<3.0.0` and `typer>=0.29.2,<1.0.0`, and `dev` extras (`pytest`, `pytest-cov`, `hypothesis`, `ruff`, `mypy`, `build`, `twine`).
3. `src/cliforge/_version.py` defines `__version__: str = "0.1.0"`, re-exported in `src/cliforge/__init__.py` via `__all__`.
4. `src/cliforge/py.typed` exists and is packaged inside the built wheel.
5. `ruff check src tests`, `ruff format --check src tests`, `mypy --strict src tests`, and `pytest` all pass with exit code `0`.
6. `python -m build` produces `dist/cliforge-0.1.0.tar.gz` and `dist/cliforge-0.1.0-py3-none-any.whl`, and `twine check dist/*` passes.

## 6. Tests
* `tests/test_package_foundation.py`:
  * Verifies `cliforge.__version__ == "0.1.0"`.
  * Verifies `typer` and `click` are not present in `sys.modules` after `import cliforge` in a fresh subprocess (permanent regression guard for the PEP 562 lazy adapter-export policy; remains active through `TC-009` per `IMPLEMENTATION_PLAN.md` §4 Rule 1 and must never be deleted, skipped, or weakened).
* Execution commands:
  ```bash
  cd CLIForge
  python --version
  uv sync --dev
  uv run ruff check src tests
  uv run ruff format --check src tests
  uv run mypy --strict src tests
  uv run pytest
  uv run python -m build && uv run twine check dist/*