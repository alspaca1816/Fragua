# ADR-0005: Structured Error Envelope and Secret Sanitization

* **Status:** Proposed
* **Date:** 2026-12-08

## Context
Automated callers need deterministic error classification on `stderr` without leaking credentials or stack traces (`FR-004`, `SEC-001`), while distinguishing internal `ExitCode` values from wire-level `ErrorCode` strings (`M-1`) and accurately scoping `stdout` guarantees (`H-1`).

## Problem
Conflating internal enum identifiers with wire `error.code` strings causes schema drift, and claiming `0` bytes on `stdout` for unbuffered legacy commands contradicts `ADR-0002`.

## Decision
1. Define canonical `ErrorEnvelope` (`cliforge.error.v1`) written strictly to `stderr` whenever `exit_code != 0`, using the authoritative wire `ErrorCode` (`StrEnum`) registry in `docs/CLI_PROTOCOL.md` §3 (`USAGE_ERROR`, `VALIDATION_ERROR`, `USER_CANCELLED`, `CONFIRMATION_REQUIRED`, `OUTPUT_VALIDATION_ERROR`, `OUTPUT_SERIALIZATION_ERROR`, `UNSUPPORTED_OUTPUT_FORMAT`, `COMMAND_ERROR`, `INTERNAL_ERROR`, `INTERRUPTED`).
2. Enforce `0` bytes on `stdout` for all CLIForge-controlled failures and contract-enabled commands; for legacy `human_only` commands that fail mid-execution, preserve prior `stdout` bytes while emitting `ErrorEnvelope` to `stderr`.
3. Scrub all error messages, details, and optional debug tracebacks through `SecretRedactor` (redacting values of `os.environ` variables whose names match `*KEY*`, `*SECRET*`, `*TOKEN*`, `*PASSWORD*`, `*PASSWD*`, `*CREDENTIAL*`, `*AUTH*`, `*PRIVATE*`, `*DSN*` with length `>= 6`, plus Bearer/Basic tokens).
4. Suppress Python stack traces by default (`debug=False`); include redacted tracebacks only when `ExecutionConfig.debug=True`.

## Alternatives Considered
* **Alternative A (Emit errors inside the `stdout` result envelope with `"ok": false`):** Write error JSON to `stdout`.
* **Alternative B (Buffer all legacy `stdout` globally to enforce `0` bytes on failure):** Monkey-patch `sys.stdout`.

## Reasons for Rejecting Alternatives
* **Alternative A** corrupts `stdout` parsers expecting `cliforge.result.v1`.
* **Alternative B** violates `ADR-0002` and breaks streaming legacy terminal output.

## Consequences
* Clear separation between wire `ErrorCode` strings and numeric `ExitCode` integers, with 100% enforceable stream invariants.

## Risks
* Over-redaction of short environment values; mitigated by minimum length `>= 6`.

## Implementation Implications
* Implemented in `TC-004` (`src/cliforge/errors.py`).

## References
* `docs/CLI_PROTOCOL.md` Section 3
* `docs/REQUIREMENTS.md` (`FR-004`, `SEC-001`)