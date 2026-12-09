# CLIForge Requirements Specification (`v0.1`)

## 1. Functional Requirements
* **`FR-001` (Typer Integration):** Integrate with existing `typer.Typer` applications without rewriting business logic, custom argument parsing, or altering existing command names, hierarchy, arguments, options, parameter types, callbacks, or `--help` output. Support global CLIForge options (`--output`, `--yes`, `--cliforge-discover`) in both root and leaf positions.
* **`FR-002` (Per-Stream TTY Detection):** Inspect `stdin`, `stdout`, and `stderr` TTY states independently via injectable streams. Resolve output format (`human` vs. `json`) from `stdout` TTY (overridable via `--output auto|human|json`) independently from confirmation prompt interactivity (`stdin` TTY).
* **`FR-003A` (Pydantic Output Contracts & Deterministic JSON):** Support declaring Pydantic v2 `BaseModel` output contracts on commands, validating return values, and serializing deterministic UTF-8 JSON (`sort_keys=True`, LF `\n`, `Decimal`/`datetime`/`UUID`/`Enum`/optional/nested models, zero raw ANSI escape bytes).
* **`FR-003B` (Legacy Command Backward Compatibility):** Preserve unmodified execution for existing commands without output contracts under `--output auto`, while rejecting explicit `--output json` on such commands with `ExitCode.UNSUPPORTED_OUTPUT` (`6`) and `error.code="UNSUPPORTED_OUTPUT_FORMAT"`.
* **`FR-004` (Structured Errors via `stderr`):** Emit canonical `cliforge.error.v1` JSON error envelopes to `stderr` on failure. Ensure `stdout` receives `0` bytes for all CLIForge-controlled failures and contract-enabled commands, while preserving prior `stdout` output if a legacy `human_only` command fails mid-execution.
* **`FR-005` (Stable Exit-Code Registry):** Provide a documented `ExitCode` registry (`0, 1, 2, 3, 4, 5, 6, 10, 130`) aligned with wire `ErrorCode` values while preserving Typer exit code `2`, preserving non-colliding host `typer.Exit(code=N)` codes, and deterministically remapping reserved exit-code collisions (`{2, 3, 4, 5, 6, 10, 130}`) to exit code `1` with `details.host_exit_code`.
* **`FR-006` (Explicit Confirmation Protocol):** Allow commands to opt into confirmation gating (`ConfirmationSpec`). Enforce confirmation after argument validation and strictly before side effects: prompt via `stderr`/`stdin` when `stdin` is TTY, proceed when `--yes` is passed, and fail with `ExitCode.CONFIRMATION_REQUIRED` (`4`) when non-interactive without `--yes`.
* **`FR-007` (Non-Executing Command Discovery):** Provide deterministic machine-readable command discovery (`cliforge.discovery.v1` via `--cliforge-discover` or API) exposing hierarchy, sorted `global_options`, parameters, choices, safe defaults, confirmation flags, and Pydantic JSON Schemas without executing callbacks.
* **`FR-008` (Conformance Testing Utilities):** Provide lightweight testing helpers (`cliforge.testing`) and a test suite verifying human/JSON output, stream separation, exit codes, confirmations, discovery, legacy compatibility, and real OS subprocess behavior.

## 2. Non-Functional, Compatibility, Security & Packaging Requirements
* **`NFR-001` (Core Independence):** Keep core modules (`core`, `output`, `errors`, `exit_codes`, `confirmation`, `discovery`) free of top-level `typer` and external `click` imports, using structural duck-typing protocols.
* **`NFR-002` (Determinism):** Produce byte-for-byte identical JSON outputs for identical inputs with zero random IDs or timestamps.
* **`CMP-001` (Runtime, Framework & OS Matrix):** Support Python `>=3.11` (`3.11`–`3.13` tested baseline, `3.14`–`3.15` forward-compatible), Pydantic `>=2.5.3,<3.0.0`, Typer `>=0.29.2,<1.0.0`, and Tier-1 POSIX (`Linux`/`macOS`) / Tier-2 `Windows` compatibility.
* **`SEC-001` (Secret Redaction & Traceback Suppression):** Redact environment secrets/tokens in errors, omit stack traces unless `debug=True`, and redact `envvar`-backed or sensitive default values during discovery.
* **`PKG-001` (Installable Package & Distribution):** Package under `src/cliforge/` with `pyproject.toml` (`hatchling`), `py.typed`, valid `sdist` and `wheel` artifacts, and clean-environment installation verification.

---

## 3. End-to-End Traceability Matrix (`45` Acceptance Criteria Verified)

| Req ID | Architecture Decision | Task Card | Acceptance Criteria | Verification Test |
|---|---|---|---|---|
| `FR-001` | `ADR-0001`, `ADR-0002` | `TC-006` | `AC-TYPER-01`, `AC-TYPER-02`, `AC-TYPER-03`, `AC-TYPER-04` | `tests/test_typer_adapter.py` |
| `FR-002` | `ADR-0004` | `TC-002` | `AC-CORE-01`..`AC-CORE-05` | `tests/test_core_streams.py` |
| `FR-003A` | `ADR-0002` | `TC-003` | `AC-OUT-01`..`AC-OUT-06` | `tests/test_output_contracts.py` |
| `FR-003B` | `ADR-0002` | `TC-003`, `TC-006` | `AC-OUT-07`, `AC-TYPER-03`, `AC-TYPER-04` | `tests/test_legacy_compat.py` |
| `FR-004` | `ADR-0005` | `TC-004`, `TC-006` | `AC-ERR-01`, `AC-ERR-02`, `AC-ERR-03`, `AC-ERR-06` | `tests/test_errors_and_exits.py`, `tests/test_legacy_compat.py` |
| `FR-005` | `ADR-0006` | `TC-004`, `TC-006` | `AC-ERR-04`, `AC-ERR-05`, `AC-TYPER-05` | `tests/test_errors_and_exits.py`, `tests/test_typer_adapter.py` |
| `FR-006` | `ADR-0007` | `TC-005`, `TC-006` | `AC-CONF-01`..`AC-CONF-05` | `tests/test_confirmation.py` |
| `FR-007` | `ADR-0008` | `TC-007` | `AC-DISC-01`..`AC-DISC-05` | `tests/test_discovery.py` |
| `FR-008` | `ADR-0001`, `ADR-0010` | `TC-008` | `AC-TEST-01`..`AC-TEST-04` | `tests/test_conformance.py`, `tests/test_subprocess.py` |
| `NFR-001` | `ADR-0001` | `TC-001`, `TC-002` | `AC-PKG-03` | `tests/test_architecture_boundaries.py` |
| `NFR-002` | `ADR-0002`, `ADR-0008` | `TC-003`, `TC-007` | `AC-OUT-02`, `AC-DISC-05` | `tests/test_determinism_properties.py` |
| `CMP-001` | `ADR-0003` | `TC-001`, `TC-009` | `AC-PKG-01`, `AC-PKG-04` | `tests/test_compatibility.py` |
| `SEC-001` | `ADR-0005`, `ADR-0008` | `TC-004`, `TC-007` | `AC-ERR-03`, `AC-DISC-03` | `tests/test_security_redaction.py` |
| `PKG-001` | `ADR-0009`, `ADR-0010` | `TC-001`, `TC-009` | `AC-PKG-01`, `AC-PKG-02`, `AC-DIST-01`..`AC-DIST-04` | Clean venv wheel/sdist build script |