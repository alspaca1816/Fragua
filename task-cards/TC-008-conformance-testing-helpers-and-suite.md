# Task Card: TC-008

## 1. Identification
* **Task ID:** `TC-008`
* **Title:** Conformance Helpers, Property/Subprocess Suites, and Full Core-Boundary Regression Suite
* **Priority:** P1 (High)
* **Target Checkpoint:** `CP-05` (MVP Acceptance Exit Gate)
* **Status:** `BLOCKED BY PREDECESSOR (PENDING CP-02 APPROVAL)` *(Requires `CP-02` owner approval and `TC-007` completion)*

## 2. Purpose
* **Objective:** Implement `src/cliforge/testing.py` (`StreamHarness` and assertion helpers), perform the serialized testing export update in `src/cliforge/__init__.py`, and execute the golden-fixture, Hypothesis property-based, real OS `subprocess`, full 6-module core-boundary (`AC-PKG-03c` / `F-11`), and documentation-consistency test suites to satisfy all `CP-05` MVP acceptance criteria.
* **Requirements Covered:** `FR-008`, `NFR-001` (`AC-PKG-03c` comprehensive 6-module boundary suite), `NFR-002`, `SEC-001`
* **Related ADRs / Decisions:** `ADR-0001` (`Accepted`), `ADR-0010` (`Accepted`), `OD-01` Option A (`[OWNER-RATIFIED]` — Linux/macOS Tier 1; Windows Tier 2 in `v0.1`)

## 3. Target Areas & File Ownership (`F-08` & `F-11`)
* **Target Areas (Create / Modify):**
  * `CLIForge/src/cliforge/testing.py` (create — must not import `pytest`)
  * `CLIForge/src/cliforge/__init__.py` (serialized update: append testing helper exports after `TC-007`)
  * `CLIForge/tests/test_conformance.py` (create)
  * `CLIForge/tests/test_determinism_properties.py` (create)
  * `CLIForge/tests/test_subprocess.py` (create)
  * `CLIForge/tests/test_architecture_boundaries.py` (create — comprehensive `AC-PKG-03c` 6-module boundary suite [`F-11`])
  * `CLIForge/tests/test_docs_consistency.py` (create — verifies `ARCHITECTURE.md` exports, `CLI_PROTOCOL.md` & `ADR-0006` codes, and `45` ACs match implementation)
* **Existing Artifacts Consumed:** `CLIForge/tests/fixtures/*.golden.json` (`5` golden fixtures).

## 4. Dependencies
* **Predecessor Task Cards:** `TC-007` (Mandatory).

## 5. Acceptance Criteria
1. **Given** `StreamHarness` and assertion helpers, **When** used across valid and invalid outputs, **Then** schema, stream-separation, and raw-ANSI invariants are enforced (`AC-TEST-01`).
2. **Given** all `5` golden fixtures in `tests/fixtures/`, **When** compared against serialized outputs, **Then** all `5` match byte-for-byte (`AC-TEST-04`).
3. **Given** Hypothesis-generated inputs and real OS child processes (`subprocess.run([sys.executable, ...])`), **When** tested, **Then** determinism, redaction, TTY, and process exit-code invariants hold (`AC-TEST-02`, `AC-TEST-03`).
4. **Given** `tests/test_architecture_boundaries.py` (`AC-PKG-03c` / `F-11`), **When** executed, **Then** all `6` core modules (`core`, `output`, `errors`, `exit_codes`, `confirmation`, `discovery`) pass isolated subprocess and AST `typer`/`click` boundary verification.
5. **Given** `tests/test_docs_consistency.py`, **When** `CP-05` completes, **Then** documentation matches implementation across all `45` acceptance criteria and `0` critical/high defects remain open.

## 6. Validation Commands (Phase 1 — `F-10`)
```bash
cd CLIForge
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest --cov=cliforge --cov-report=term-missing
```
