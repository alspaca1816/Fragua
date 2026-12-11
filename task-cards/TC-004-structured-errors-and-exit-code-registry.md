# Task Card: TC-004

## 1. Identification
* **Task ID:** `TC-004`
* **Title:** Structured Errors via `stderr` and Stable Exit-Code Registry
* **Priority:** P0 (Blocker)
* **Target Checkpoint:** `CP-04` (Protocol Integration)
* **Status:** `BLOCKED BY PREDECESSOR (PENDING CP-02 APPROVAL)` *(Requires `CP-02` owner approval and `TC-002` completion)*

## 2. Purpose
* **Objective:** Implement `src/cliforge/exit_codes.py` and `src/cliforge/errors.py` defining `ExitCode`, wire `ErrorCode`, `CLIForgeError`, `ErrorEnvelope` (`cliforge.error.v1`), `SecretRedactor`, traceback suppression, duck-typed exception mapping (with reserved collision remapping), and atomic `stderr` emission.
* **Requirements Covered:** `FR-004`, `FR-005`, `SEC-001`, `NFR-001` (`AC-PKG-03b` `exit_codes.py`/`errors.py` import checks)
* **Related ADRs / Decisions:** `ADR-0001` (`Accepted`), `ADR-0005` (`Accepted`), `ADR-0006` (`Accepted`), `OD-03` Option A (`[OWNER-RATIFIED]` — structural `typing.Protocol` exception interfaces)

## 3. Target Areas & File Ownership (`F-08`)
* **Target Areas (Create):**
  * `CLIForge/src/cliforge/exit_codes.py`
  * `CLIForge/src/cliforge/errors.py`
  * `CLIForge/tests/test_errors_and_exits.py`
* **Prohibited Modifications:** **Do NOT modify `src/cliforge/__init__.py`** (public export assembly is centralized in `TC-006` so Batch 3 `TC-003` || `TC-004` stays 100% file-disjoint per `F-08`).

## 4. Dependencies
* **Predecessor Task Cards:** `TC-002` (Mandatory — `StreamSet`, `ResolvedFormat`).
* **Parallelization Note:** Executes concurrently with `TC-003` in Batch 3 with zero shared files.

## 5. Acceptance Criteria
1. **Given** `ExitCode` (`0, 1, 2, 3, 4, 5, 6, 10, 130`) and `ErrorCode`, **When** inspected, **Then** all codes match `docs/CLI_PROTOCOL.md` §3 and `ADR-0006` (`Accepted`) (`AC-ERR-04`).
2. **Given** exceptions mapped via `map_exception_to_envelope`, **When** serialized, **Then** Golden Fixtures 2A, 2B, and 2C in `tests/fixtures/` match byte-for-byte (`AC-ERR-02`).
3. **Given** host exit exceptions with `exit_code=42` vs. colliding `exit_code=4`, **When** mapped, **Then** `42` preserves `exit_code=42` and `4` remaps to `exit_code=1` with `details={"host_exit_code": 4, "remapped_from_reserved": True}` (`AC-ERR-05`, `AC-TYPER-05`).
4. **Given** `os.environ["API_SECRET_TOKEN"] = "top_secret_987"` inside an exception message with `debug=False`, **When** mapped, **Then** `"top_secret_987"` becomes `"[REDACTED]"` and no traceback appears (`AC-ERR-03`).
5. **Given** `emit_error(...)` and clean subprocess imports of `cliforge.exit_codes` and `cliforge.errors`, **Then** `streams.stdout` receives `0` bytes and neither `typer` nor `click` is imported (`AC-ERR-01`, `AC-PKG-03b`).

## 6. Validation Commands (Phase 1 — `F-10`)
```bash
cd CLIForge
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest tests/test_errors_and_exits.py
```
