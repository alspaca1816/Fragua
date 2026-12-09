# Task Card: TC-008

## Metadata
* **Task ID:** `TC-008`
* **Title:** Conformance Testing Helpers, Property Tests, and Subprocess Suite
* **Priority:** P1 (High)
* **Status:** Pending CP-1/CP-2 Approval
* **Dependencies:** `TC-006`, `TC-007`
* **Related Requirements:** `FR-008`, `NFR-002`, `SEC-001`
* **Related ADRs:** `ADR-0001`, `ADR-0010`

## 1. Objective
Implement `src/cliforge/testing.py` providing reusable conformance testing helpers for host applications, plus the complete golden-fixture, Hypothesis property-based, and real OS `subprocess` test suites (`CP-5`).

## 2. Context
Per `FR-008` and `docs/TESTING.md`, CLIForge must ship lightweight testing utilities (`StreamHarness`, protocol assertions) built on standard `pytest` and verify real process-level behavior (`stdout` bytes with LF `\n`, `stderr` bytes, OS exit codes) rather than relying solely on in-process function calls.

## 3. Target Areas
* Create `CLIForge/src/cliforge/testing.py`
* Create golden fixtures in `CLIForge/tests/fixtures/`:
  * `result_deploy.golden.json`
  * `error_confirmation_required.golden.json`
  * `error_unsupported_output.golden.json`
  * `error_output_validation.golden.json`
  * `discovery_svc_ctl.golden.json`
* Create `CLIForge/tests/test_conformance.py`
* Create `CLIForge/tests/test_determinism_properties.py`
* Create `CLIForge/tests/test_subprocess.py`

## 4. Constraints
* Do **not** build a custom test runner; `cliforge.testing` must provide plain Python/pytest-compatible helpers and assertions.
* `src/cliforge/testing.py` must remain importable without importing `pytest` at runtime (so runtime wheel installations do not require `pytest` installed).
* Subprocess tests must be cross-platform (`sys.executable`, explicit `encoding="utf-8"` / binary byte checks).

## 5. Acceptance Criteria
1. `StreamHarness` provides configurable `stdin_tty`, `stdout_tty`, `stderr_tty` streams and captures `stdout_text`, `stderr_text`, `stdout_json()`, and `stderr_json()`.
2. Assertion helpers (`assert_json_result`, `assert_json_error`, `assert_discovery_document`, `assert_clean_error_streams`, `assert_no_raw_ansi`) validate protocol conformance and fail with clear `AssertionError` messages on violations.
3. All 5 golden fixtures match serialized outputs byte-for-byte.
4. Hypothesis property tests in `tests/test_determinism_properties.py` verify JSON determinism, `SecretRedactor` scrubbing, and TTY resolution across generated inputs.
5. Real `subprocess.run` tests in `tests/test_subprocess.py` verify actual OS `stdout`, `stderr`, and exit codes (`0, 1, 2, 3, 4, 5, 6`), plus `BrokenPipeError` clean termination.

## 6. Tests
* Execution commands:
  ```bash
  cd CLIForge
  uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy --strict src tests
  uv run pytest --cov=cliforge --cov-report=term-missing