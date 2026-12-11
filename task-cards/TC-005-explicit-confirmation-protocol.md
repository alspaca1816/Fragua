# Task Card: TC-005

## 1. Identification
* **Task ID:** `TC-005`
* **Title:** Explicit Confirmation Protocol and `--yes` Enforcement
* **Priority:** P0 (Blocker)
* **Target Checkpoint:** `CP-04` (Protocol Integration)
* **Status:** `BLOCKED BY PREDECESSOR (PENDING CP-02 APPROVAL)` *(Requires `CP-02` owner approval and `TC-004` completion)*

## 2. Purpose
* **Objective:** Implement `src/cliforge/confirmation.py` providing `ConfirmationSpec` and `enforce_confirmation(...)` so designated commands require explicit user confirmation interactively (via `stderr`/`stdin`) or `--yes` non-interactively before side effects run.
* **Requirements Covered:** `FR-006`, `NFR-001` (`AC-PKG-03b` `confirmation.py` import check)
* **Related ADRs / Decisions:** `ADR-0001` (`Accepted`), `ADR-0007` (`Accepted`), `OD-02` Option A (`[OWNER-RATIFIED]` — dual-position `--yes`)

## 3. Target Areas & File Ownership (`F-08`)
* **Target Areas (Create):**
  * `CLIForge/src/cliforge/confirmation.py`
  * `CLIForge/tests/test_confirmation.py`
* **Prohibited Modifications:** **Do NOT modify `src/cliforge/__init__.py`** (public export assembly is centralized in `TC-006` per `F-08`).

## 4. Dependencies
* **Predecessor Task Cards:** `TC-004` (Mandatory — `CLIForgeError`, `ErrorCode`, `ExitCode`, and transitively `TC-002`).

## 5. Acceptance Criteria
1. **Given** `ConfirmationSpec(prompt="Deploy service to production?")`, `yes=False`, and `stdin_tty=False`, **When** `enforce_confirmation("deploy", spec, False, streams)` runs, **Then** `ConfirmationRequiredError` serializes to `tests/fixtures/error_confirmation_required.golden.json` byte-for-byte (`AC-CONF-03`).
2. **Given** `stdin_tty=True`, `stdout_tty=False`, and `yes=False`, **When** `streams.stdin` yields `"y\n"` or `"YES\n"`, **Then** prompt writes solely to `streams.stderr`, `streams.stdout` has `0` bytes, and `enforce_confirmation` returns cleanly (`AC-CONF-01`, `AC-CONF-02`).
3. **Given** `stdin_tty=True` and `yes=False`, **When** `streams.stdin` yields `"n\n"`, `"\n"`, or EOF `""`, **Then** `UserCancelledError` (`exit_code=3`) is raised (`AC-CONF-02`).
4. **Given** `stdin_tty=False` and `yes=True`, **When** `enforce_confirmation` runs, **Then** it returns immediately without reading `stdin` or writing `stderr` (`AC-CONF-04`).
5. **Given** `import cliforge.confirmation` in a clean subprocess, **When** `sys.modules` is checked, **Then** neither `typer` nor `click` is imported (`AC-PKG-03b`).

## 6. Validation Commands (Phase 1 — `F-10`)
```bash
cd CLIForge
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest tests/test_confirmation.py
```
