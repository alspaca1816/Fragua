# Task Card: TC-002

## 1. Identification
* **Task ID:** `TC-002`
* **Title:** Streams, Execution Configuration, and Per-Stream TTY Negotiation
* **Priority:** P0 (Blocker)
* **Target Checkpoint:** `CP-04` (Protocol Integration)
* **Status:** `BLOCKED BY PREDECESSOR` *(`TC-001` completion and its documented `CP-03` checkpoint evidence required; downstream progression remains subject to the documented checkpoint gates.)*

## 2. Purpose
* **Objective:** Implement `src/cliforge/core.py` providing injectable `StreamSet` I/O streams, safe per-stream TTY inspection (`is_stream_tty`), `OutputMode`, `ResolvedFormat`, `ExecutionConfig`, and independent resolution of output format vs. interactive confirmation capability.
* **Requirements Covered:** `FR-002`, `NFR-001` (`AC-PKG-03b` `core.py` import check)
* **Related ADRs / Decisions:** `ADR-0001` (`Accepted`), `ADR-0004` (`Accepted`)

## 3. Target Areas & File Ownership (`F-08`)
* **Target Areas (Create):**
  * `src/cliforge/core.py`
  * `tests/test_core_streams.py`
* **Prohibited Modifications:** **Do NOT modify `src/cliforge/__init__.py`** (public export assembly is centralized in `TC-006` per `F-08`).

## 4. Dependencies
* **Predecessor Task Cards:** `TC-001` (Mandatory).

## 5. Acceptance Criteria
1. **Given** all 8 `(stdin_tty, stdout_tty, stderr_tty)` states with `OutputMode.AUTO`, **When** `resolve_output_format` runs, **Then** `stdout_tty=True` returns `ResolvedFormat.HUMAN` and `stdout_tty=False` returns `ResolvedFormat.JSON` (`AC-CORE-01`, `AC-CORE-02`).
2. **Given** `OutputMode.JSON` or `OutputMode.HUMAN`, **When** `resolve_output_format` runs, **Then** explicit mode overrides `stdout.isatty()` in all 8 states (`AC-CORE-03`, `AC-CORE-04`).
3. **Given** `yes=False`, `stdout_tty=False`, and `stdin_tty=True`, **When** `can_prompt_interactively` runs, **Then** it returns `True`.
4. **Given** a closed `io.StringIO` or mock stream lacking `.isatty()`, **When** `is_stream_tty` runs, **Then** it returns `False` without raising (`AC-CORE-05`).
5. **Given** `import cliforge.core` in a clean subprocess, **When** `sys.modules` is checked, **Then** neither `typer` nor `click` is imported (`AC-PKG-03b`).

## 6. Validation Commands (Phase 1 — `F-10`)
```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest tests/test_core_streams.py
```
