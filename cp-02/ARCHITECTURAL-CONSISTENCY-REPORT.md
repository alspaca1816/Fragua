# CP-02 Architectural Consistency Report

* **Checkpoint:** `CP-02`
* **Date:** 2026-12-08
* **Scope:** Cross-validation of `ARCHITECTURE.md`, `CLI_PROTOCOL.md`, `COMPATIBILITY.md`, `ADR-0001`–`ADR-0010`, `REQUIREMENTS.md`, `ACCEPTANCE_CRITERIA.md`, `IMPLEMENTATION_PLAN.md`, `TESTING.md`, and `TC-001`–`TC-009`.

---

## 1. Ten-Area Architectural Consistency Matrix

| Architectural Area | Authoritative Specification | Task Card Ownership | Consistency Verification Result |
|---|---|---|---|
| **1. Core / Adapter Boundaries** | `ADR-0001`, `ARCHITECTURE.md` §3: Core modules (`core`, `output`, `errors`, `exit_codes`, `confirmation`, `discovery`) have zero top-level `typer` or external `click` imports; structural `typing.Protocol` duck-typing is used in `errors.py` and `discovery.py`. | `TC-001` (boundary test), `TC-002`, `TC-003`, `TC-004`, `TC-005`, `TC-007` (core); `TC-006` (`adapters/typer.py`). | **PASS** — Enforced by `tests/test_package_foundation.py` and `tests/test_architecture_boundaries.py`. |
| **2. Output Contract & Serialization** | `ADR-0002`, `CLI_PROTOCOL.md` §2: Pydantic v2 `BaseModel` validation, atomic canonical UTF-8 JSON (`sort_keys=True`, `separators=(",", ":")`, `allow_nan=False`, LF `\n`), `\u001b` ESC escaping, `BrokenPipeError` clean exit, and legacy `human_only` pass-through. | `TC-003` (`output.py`), `TC-006` (`adapters/typer.py`). | **PASS** — `TC-003` depends on `TC-004` so `OutputValidationError` and `OutputSerializationError` inherit directly from `CLIForgeError`. |
| **3. Error Model & Exit-Code Mapping** | `ADR-0005`, `ADR-0006`, `CLI_PROTOCOL.md` §3: 10 wire `ErrorCode` (`StrEnum`) values mapped to 9 numeric `ExitCode` (`IntEnum`) values (`0,1,2,3,4,5,6,10,130`), preserving non-reserved host `typer.Exit(code=N)` and remapping reserved collisions (`{2,3,4,5,6,10,130}`) to `1` with `details.host_exit_code`. | `TC-004` (`exit_codes.py`, `errors.py`), `TC-006` (adapter exception hook). | **PASS** — Single authoritative mapping table in `CLI_PROTOCOL.md` §3. |
| **4. `stdout` / `stderr` Separation** | `ARCHITECTURE.md` §4, `CLI_PROTOCOL.md` §3: `0` bytes on `stdout` for all CLIForge-controlled failures and contract-enabled commands; legacy `human_only` commands preserve prior `stdout` writes if failing mid-execution while `stderr` receives `ErrorEnvelope`. | `TC-003`, `TC-004`, `TC-005`, `TC-006`, `TC-008`. | **PASS** — Explicitly covered by `AC-ERR-01`, `AC-ERR-06`, and `tests/test_legacy_compat.py`. |
| **5. TTY & Output Mode Policy** | `ADR-0004`, `ARCHITECTURE.md` §4: Independent `stdin`, `stdout`, `stderr` TTY checks on injectable `StreamSet`; output format driven by `--output` and `stdout.isatty()`; prompt interactivity driven by `--yes` and `stdin.isatty()`. | `TC-002` (`core.py`). | **PASS** — All 8 combinations parameterized in `tests/test_core_streams.py`. |
| **6. Confirmation Policy** | `ADR-0007`, `ARCHITECTURE.md` §6: `ConfirmationSpec` evaluated after parameter validation (`exit_code=2`) and strictly before side effects; prompts on `stderr`, reads `stdin`; non-TTY without `--yes` fails with `CONFIRMATION_REQUIRED` (`4`). | `TC-005` (`confirmation.py`), `TC-006` (adapter lifecycle). | **PASS** — Verified by side-effect spy tests (`AC-CONF-01`..`05`). |
| **7. Command Discovery** | `ADR-0008`, `CLI_PROTOCOL.md` §4: Duck-typed non-executing command tree inspection (`cliforge.discovery.v1`), `commands[]` sorted by `path`, `global_options[]` sorted by `name`, `hidden=True` excluded, `envvar`/sensitive defaults redacted, `--cliforge-discover` always emits JSON. | `TC-007` (`discovery.py`, `adapters/typer.py`). | **PASS** — Golden Fixture 3 matches schema and sort order byte-for-byte. |
| **8. Compatibility Matrix** | `ADR-0003`, `COMPATIBILITY.md`: `requires-python = ">=3.11"` (`3.11`–`3.13` baseline, `3.14`–`3.15` forward-compatible), `pydantic>=2.5.3,<3.0.0`, `typer>=0.29.2,<1.0.0`, no standalone `click` dependency, Tier-1 Linux/macOS & Tier-2 Windows. | `TC-001` (`pyproject.toml`), `TC-006` (runtime version `UserWarning`), `TC-009` (clean-venv check). | **PASS** — Pending `OD-01` and `OD-03` owner ratification. |
| **9. Public API & Exports** | `AGENTS.md` §4, `ARCHITECTURE.md` §8: Canonical class `CLIForge` (and `adapt_typer`), `ExecutionConfig`, `StreamSet`, `OutputMode`, `ResolvedFormat`, `OutputContract`, `ConfirmationSpec`, `ExitCode`, `ErrorCode`, `CLIForgeError`, `ErrorEnvelope`, `SecretRedactor`, `discover_commands`, `DiscoveryDocument`. | `TC-001`–`TC-007` (`src/cliforge/__init__.py` `__all__`). | **PASS** — Zero deprecated `CLIForgeTyper` references remain. |
| **10. Packaging & Distribution** | `ADR-0009`, `ADR-0010`: `src/cliforge/` layout, `hatchling` backend, PEP 561 `py.typed`, no `[project.scripts]` executable, `sdist` + `wheel` validated via `twine check` and isolated `venv` install. | `TC-001`, `TC-009`. | **PASS** — Pending `OD-04` owner ratification. |

---

## 2. Structural Integrity Audit
* **Circular Package Dependencies:** **None.** Dependency flow is strictly unidirectional:
  `exit_codes` → `errors` → (`output`, `confirmation`) → `discovery` → `adapters.typer` → `__init__.py` (with `core` imported by `output`, `errors`, `confirmation`, `adapters.typer`, and `testing`).
* **Duplicate Responsibilities:** **None.** Typer owns CLI parsing, parameter conversion, Pydantic input validation, and `--help`; CLIForge owns output contracts, stream separation, structured errors, exit codes, confirmations, and discovery.
* **Shared-File Contention Check:** **Resolved.** Each source module is owned by a single primary Task Card (`core.py` → `TC-002`; `exit_codes.py` & `errors.py` → `TC-004`; `output.py` → `TC-003`; `confirmation.py` → `TC-005`; `adapters/typer.py` → `TC-006`; `discovery.py` → `TC-007`; `testing.py` → `TC-008`).