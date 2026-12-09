# Task Card: TC-004

## Metadata
* **Task ID:** `TC-004`
* **Title:** Structured Errors via `stderr` and Stable Exit-Code Registry
* **Priority:** P0 (Blocker)
* **Status:** Pending CP-1/CP-2 Approval
* **Dependencies:** `TC-002` (connects cleanly with `TC-003` output error types)
* **Related Requirements:** `FR-004`, `FR-005`, `SEC-001`, `NFR-001`
* **Related ADRs:** `ADR-0001`, `ADR-0005`, `ADR-0006`

## 1. Objective
Implement `src/cliforge/exit_codes.py` and `src/cliforge/errors.py` defining the `ExitCode` (`IntEnum`) registry, wire `ErrorCode` (`StrEnum`), `CLIForgeError` exception hierarchy, `ErrorEnvelope` (`cliforge.error.v1`), `SecretRedactor`, traceback suppression policy, structural duck-typed exception mapping (including reserved exit-code collision remapping), and `stderr` error emission.

## 2. Context
Per `docs/CLI_PROTOCOL.md` Section 3, `ADR-0005`, and `ADR-0006`, wire `error.code` strings are governed by `ErrorCode` (`StrEnum`), distinct from internal `ExitCode` (`IntEnum`) integers. Because Typer `0.29.x` vendors Click (`typer._click`), `errors.py` must classify usage, abort, and exit exceptions via structural duck-typing protocols (`UsageErrorLike`, `AbortLike`, `ExitExceptionLike`) rather than importing `typer` or standalone `click`. Host `typer.Exit(code=N)` codes colliding with reserved CLIForge exit codes `{2, 3, 4, 5, 6, 10, 130}` must remap deterministically to `ExitCode.COMMAND_ERROR` (`1`) with `details={"host_exit_code": N, "remapped_from_reserved": true}`.

## 3. Target Areas
* Create `CLIForge/src/cliforge/exit_codes.py`
* Create `CLIForge/src/cliforge/errors.py`
* Update `CLIForge/src/cliforge/output.py` (ensure `OutputValidationError` emits `ErrorCode.OUTPUT_VALIDATION_ERROR` and `OutputSerializationError` emits `ErrorCode.OUTPUT_SERIALIZATION_ERROR`, both with `ExitCode.OUTPUT_ERROR = 5`)
* Update `CLIForge/src/cliforge/__init__.py` (export `ExitCode`, `ErrorCode`, `CLIForgeError`, `ErrorEnvelope`, `SecretRedactor`, `emit_error`)
* Create `CLIForge/tests/test_errors_and_exits.py`

## 4. Constraints
* `exit_codes.py` and `errors.py` must **not** import `typer` or `click` at top level (`C-1` / `ADR-0001`).
* Never print stack traces when `config.debug` is `False`.
* Never emit error text to `streams.stdout`.
* Redact values of `os.environ` variables whose names match sensitive patterns (`KEY`, `SECRET`, `TOKEN`, `PASSWORD`, `PASSWD`, `CREDENTIAL`, `AUTH`, `PRIVATE`, `DSN`, length `>= 6`) as well as Bearer/Basic auth headers.

## 5. Acceptance Criteria
1. `ExitCode` (`IntEnum`) defines `SUCCESS=0`, `COMMAND_ERROR=1`, `USAGE_ERROR=2`, `USER_CANCELLED=3`, `CONFIRMATION_REQUIRED=4`, `OUTPUT_ERROR=5`, `UNSUPPORTED_OUTPUT=6`, `INTERNAL_ERROR=10`, `INTERRUPTED=130`.
2. `ErrorCode` (`StrEnum`) defines all 10 authoritative wire codes from `CLI_PROTOCOL.md` §3 (`USAGE_ERROR`, `VALIDATION_ERROR`, `USER_CANCELLED`, `CONFIRMATION_REQUIRED`, `OUTPUT_VALIDATION_ERROR`, `OUTPUT_SERIALIZATION_ERROR`, `UNSUPPORTED_OUTPUT_FORMAT`, `COMMAND_ERROR`, `INTERNAL_ERROR`, `INTERRUPTED`).
3. `map_exception_to_envelope(exc, command=..., debug=...)` maps duck-typed usage errors → `2`, validation errors → `2` (`VALIDATION_ERROR`), `ConfirmationRequiredError` → `4`, `UserCancelledError` / duck-typed abort → `3`, `KeyboardInterrupt` → `130`, `OutputValidationError` → `5` (`OUTPUT_VALIDATION_ERROR`), `OutputSerializationError` → `5` (`OUTPUT_SERIALIZATION_ERROR`), `UnsupportedOutputError` → `6` (`UNSUPPORTED_OUTPUT_FORMAT`), non-reserved host `Exit(code=42)` → `42` (`details={"host_exit_code": 42}`), reserved collision `Exit(code=4)` → `1` (`details={"host_exit_code": 4, "remapped_from_reserved": true}`), and uncaught `Exception` → `10` (`INTERNAL_ERROR`).
4. Serialized `ErrorEnvelope` matches Golden Fixtures 2A, 2B, and 2C in `docs/CLI_PROTOCOL.md` byte-for-byte.
5. `SecretRedactor` replaces sensitive env values in `message`, `details`, and debug tracebacks with `"[REDACTED]"`.
6. `emit_error(...)` writes atomically to `streams.stderr` and never touches `streams.stdout`.

## 6. Tests
* `tests/test_errors_and_exits.py`:
  * Golden Fixtures 2B (`UNSUPPORTED_OUTPUT_FORMAT`) and 2C (`OUTPUT_VALIDATION_ERROR`) byte-for-byte comparison.
  * Mapping tests for every `ExitCode` and `ErrorCode` value, custom host exit code `42`, reserved collision exit code `4` → `1`, and `0`.
  * Secret redaction test with `os.environ["API_SECRET_TOKEN"] = "super_secret_value_123"` appearing inside an exception message.
  * `debug=False` vs `debug=True` traceback behavior.
* Execution commands:
  ```bash
  cd CLIForge
  uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy --strict src tests && uv run pytest tests/test_errors_and_exits.py