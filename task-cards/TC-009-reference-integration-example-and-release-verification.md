# Task Card: TC-009

## Metadata
* **Task ID:** `TC-009`
* **Title:** Reference Typer Integration Example and Clean-Environment Release Verification
* **Priority:** P1 (High)
* **Status:** Pending CP-1/CP-2 Approval
* **Dependencies:** `TC-008`
* **Related Requirements:** `FR-001`, `PKG-001`, `CMP-001`
* **Related ADRs:** `ADR-0003`, `ADR-0009`, `ADR-0010`

## 1. Objective
Deliver the runnable reference integration example (`examples/task_runner_cli.py`), verify building `sdist` and `wheel` distributions, install the wheel into an isolated virtual environment outside the repository, and verify all `CP-6` release readiness criteria.

## 2. Context
Per Section 7, Section 8.2, and `docs/TESTING.md` Section 4, CLIForge `v0.1` is only accepted once built distributions (`sdist` and `wheel`) install cleanly into a fresh virtual environment and successfully power an end-to-end Typer CLI application without relying on source-tree paths.

## 3. Target Areas
* Create `CLIForge/examples/task_runner_cli.py`
* Create `CLIForge/tests/test_example_integration.py`
* Update `CLIForge/README.md` with accurate installation, quickstart, and protocol examples

## 4. Constraints
* Do **not** reserve names on or publish/upload distributions to PyPI or any external index (`ADR-0009` / `OD-04`).
* Do **not** include `examples/` or `tests/` inside the built wheel (`pyproject.toml` wheel packages = `["src/cliforge"]`).
* Remove any temporary virtual environments created in `/tmp` after verification.

## 5. Acceptance Criteria
1. `examples/task_runner_cli.py` demonstrates:
   * A legacy `human_only` command.
   * A structured command with a Pydantic v2 `BaseModel` output contract.
   * A confirmation-required mutating command (`ConfirmationSpec`).
   * Dual-position global options (`--output`, `--yes`, `--cliforge-discover`) and structured error handling.
2. `uv run python -m build` produces `dist/cliforge-0.1.0.tar.gz` and `dist/cliforge-0.1.0-py3-none-any.whl`, and `uv run twine check dist/*` passes.
3. Installing `dist/cliforge-0.1.0-py3-none-any.whl` into a clean virtual environment outside `CLIForge/` allows importing `cliforge` and running `examples/task_runner_cli.py` across `--cliforge-discover`, `--output json`, confirmation rejection (`exit 4`), and confirmation approval (`--yes`, `exit 0`).
4. Authoritative quality gates (`ruff check src tests examples`, `ruff format --check src tests examples`, `mypy --strict src tests examples`, `pytest --cov=cliforge`) pass with zero errors.

## 6. Tests
* `tests/test_example_integration.py` tests `examples/task_runner_cli.py` via `cliforge.testing.StreamHarness` and `subprocess`.
* Clean-environment verification commands:
  ```bash
  cd CLIForge
  uv run ruff check src tests examples
  uv run ruff format --check src tests examples
  uv run mypy --strict src tests examples
  uv run pytest --cov=cliforge --cov-report=term-missing
  uv run python -m build
  uv run twine check dist/*
  python -m venv /tmp/cliforge-verify-venv
  /tmp/cliforge-verify-venv/bin/pip install dist/cliforge-0.1.0-py3-none-any.whl
  /tmp/cliforge-verify-venv/bin/python examples/task_runner_cli.py --cliforge-discover
  rm -rf /tmp/cliforge-verify-venv