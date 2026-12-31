# CP-04 Closure Record — Protocol Integration

* **Checkpoint:** `CP-04` — Protocol Integration
* **Associated Task Cards:** `TC-002` through `TC-007`
* **Closure Date:** 2026-12-29 (`America/Bogota`)
* **Repository:** `alspaca1816/Fragua` (`https://github.com/alspaca1816/Fragua`)
* **Governance Status:** **`CP-04 CLOSED — OWNER-APPROVED`**
* **Owner-Approved Baseline:** local working tree reviewed by the Builder and independent reviewers; HEAD / `origin/main` remain at `ccdaf4828ee1551bbf6b98d6769132b045311a6c` (unchanged). No closure commit SHA is invented or claimed; the Project Owner retains all commit authority.

## 1. Owner Governance Decisions

* **`CP-04` Closure (`[OWNER-APPROVED]`, 2026-12-29 `America/Bogota`):** Following acceptance of `TC-007` WITH FINDINGS and Independent Technical Review R2 (`APPROVED WITH FINDINGS`), the Project Owner explicitly approved `CP-04 CLOSED — OWNER-APPROVED`. This authorization permits **only** the creation of this canonical closure record and the corresponding closure-status entry in `docs/TESTING.md`.
* **Canonical record:** `cp-04/CP-04-CLOSURE-RECORD.md`, following `cp-03/CP-03-CLOSURE-RECORD.md` structure.
* **Predecessor state:** `CP-03 CLOSED — OWNER-APPROVED` (2026-12-25, `D-01`/`D-02`, baseline `7ec4a24b4170a95534e6e138c58b166cb761d772`; `cp-03/CP-03-CLOSURE-RECORD.md`). `TC-006` ACCEPTED; `TC-007` ACCEPTED WITH FINDINGS.
* **Explicit limits:** no implementation changes, remediation, Git operations, later Task Card authorization, or PyPI action is authorized by this decision.

## 2. Evidence Terminology, Provenance, and Local-State Qualification

* **`BE` — Builder Evidence:** operation or command executed by the Builder, supported by the Builder's report.
* **`SV` — Source Verified:** inspection of source, tests, fixtures, or configuration establishes the stated property.
* **`RV` — Repository Verified:** Git repository state, commits, hashes, or recorded Owner decisions establish the stated property.
* **`EV` — Execution Verified:** an independent reviewer actually executed the relevant operation and observed its result.
* **`NOT VERIFIED`:** evidence is unavailable, incomplete, or inconclusive. Evidence provenance is **never upgraded** merely because a result appears in this closure record or in a passing aggregate test suite.

**Critical baseline qualification (`RV`/`EV`):** the accepted `CP-04` implementation evidence is the **local uncommitted working-tree state** reviewed by the Builder and independent reviewers. It is **not** represented by HEAD `ccdaf4828ee1551bbf6b98d6769132b045311a6c` or by remote `main`: HEAD and `origin/main` remained unchanged throughout both TC-007 reviews, while the working tree carried 3 tracked modifications and 14 untracked entries (including all TC-002–TC-007 implementation and test modules). No implementation described in this record is committed, merged, or present on remote `main`. This closure records the Owner's acceptance of that local evidence baseline; it does not perform or authorize Git reconciliation.

**Independent R2 report:** `C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-tc007-r2-verify\TC-007-R2-REVIEW-REPORT.md` (external review artifact, not committed to the repository; `RV` path reference / `BE` content origin, with its independently reproduced checks classified `EV` below).

**Execution environment (`EV`/`BE`):** Windows, Python `3.14.5`, Typer `0.29.3`, Pydantic `2.14.4`. Tier-1 Linux/macOS and Python `3.11`–`3.13` matrix evidence does not exist and is deferred to `CP-06` / `TC-009`.

## 3. Exit-Criteria Matrix — `CP-04` Stop Gate and Cross-Checkpoint Requirements

| Requirement and authoritative source | Evidence and provenance | Status | Remaining limitation / future assignment |
|---|---|---|---|
| `CP-04` predecessor/authorization (`AGENTS.md` §5; `docs/IMPLEMENTATION_PLAN.md` §1; `cp-03/CP-03-CLOSURE-RECORD.md`) | `CP-03` closed 2026-12-25 (`RV`); `CP-04` closure `[OWNER-APPROVED]` 2026-12-29 (`America/Bogota`), closing `TC-002`–`TC-007` local working-tree evidence (`RV`). | Satisfied | Authorizes only this record + `docs/TESTING.md` entry; no later Task Card. |
| `CP-04` stop gate: output contracts, automatic JSON, `stdout`/`stderr` separation, structured errors, exit codes, confirmations, discovery (`docs/IMPLEMENTATION_PLAN.md` §1) | Six implementations and their suites present in working tree (`SV`: `core.py`, `output.py`, `errors.py`, `exit_codes.py`, `confirmation.py`, `adapters/typer.py`, `discovery.py`, 9 test modules); full suite `346 passed` (`BE`, `EV`); Golden Fixtures 1–3 and per-criterion matrix §4 (`SV`, `EV` where reproduced). | Satisfied | Windows/Python `3.14.5` only; OD-01 Tier-1 deferred to `CP-06`. |
| `AC-PKG-03b` six-module core import isolation (`docs/ACCEPTANCE_CRITERIA.md` §1; `F-11`) | Per-module unit tests in `test_core_streams.py:403`, `test_output_contracts.py:550`, `test_errors_and_exits.py:412`, `test_confirmation.py:437`, `test_discovery.py:869` (`SV`); independent clean-subprocess `-I -B` check of all six modules reproduced (`EV`). | Satisfied for `AC-PKG-03b` | **Not** `AC-PKG-03c` (full six-module architecture-boundary regression suite belongs to `CP-05` / `TC-008`). |
| Five golden fixtures (`docs/CLI_PROTOCOL.md`; `docs/TESTING.md` §3) | All five files present in `tests/fixtures/` with exact verified hashes (§5); Golden Fixture 3 byte-equality reproduced on CLI root, CLI leaf, and programmatic paths (`EV`); Golden Fixture 1 / 2A–2C covered by `test_output_contracts.py` and `test_errors_and_exits.py` (`SV`, `BE`, full-suite `EV`). | Satisfied | No fixture was modified by this closure. |
| `AC-PKG-04` Phase 1 quality gates (`docs/ACCEPTANCE_CRITERIA.md` §1; `AGENTS.md` §4) | Ruff check/format, strict mypy, pytest with coverage: `346 passed`, `91%` (`BE`/`EV`; §6). | Satisfied | Phase 1 scope (`src tests`) only; `examples/` does not exist. |
| Independent review and Owner acceptance history | TC-007 R1 (`APPROVED WITH FINDINGS`) → targeted remediation → TC-007 R2 (`APPROVED WITH FINDINGS`) → Owner ACCEPTED WITH FINDINGS (`SV`/`RV`/`EV`); see §7. | Satisfied | Archival presence of original TC-002–TC-006 independent review reports is **`NOT VERIFIED`** (§7). |
| Accepted findings, residuals, deferred scope (`AGENTS.md`; Owner decisions) | Full disposition table §8; deferred scope §9. | Satisfied | F-R2-01, F-R1-03, F-R1-05, lone CLI `commands: []`, and CP-03-carried residuals retained explicitly. |

## 4. Acceptance-Criteria Coverage by Task Card

Evidence summary: `SV` = working-tree implementation and test assertions inspected; `BE` = Builder-reported suite execution for that Task Card; `EV` = independently executed by the TC-007 R2 reviewer (full 346-test suite, targeted probes, clean-subprocess isolation, TC-006 regression probes, Golden Fixture 3, packaging). Where only the aggregate full suite was independently executed, per-criterion detail remains `SV`/`BE` and is **not** upgraded to `EV`. TC-002–TC-006 original cycle review reports are not archived in the repository (**`NOT VERIFIED`**); their acceptance is established by the Owner's `CP-04` closure authorization, working-tree evidence, and R2's reproduced shared checks.

### 4.1 `TC-002` — Core Streams and TTY Negotiation (`tests/test_core_streams.py`)

* `AC-CORE-01`–`AC-CORE-04`: `resolve_output_format` / `is_stream_tty` behavior across 8 `(stdin_tty, stdout_tty, stderr_tty)` combinations × 3 `OutputMode` values (`SV`; Builder 24-case matrix `BE`; included in 346-test `EV`).
* `AC-CORE-05`: closed/custom stream objects lacking `.isatty()` return `False` (`SV`; `BE`; included in `EV`).
* `AC-PKG-03b` `cliforge.core`: `test_core_import_isolated_from_frameworks` (`SV`); reproduced in clean `-I` subprocess (`EV`).

### 4.2 `TC-003` — Output Contracts and Deterministic Serialization (`tests/test_output_contracts.py`)

* `AC-OUT-01`: canonical `cliforge.result.v1` JSON (`sort_keys`, compact separators, `allow_nan=False`, trailing LF) byte-matching Golden Fixture 1 (`SV`; `BE`; `EV` full-suite).
* `AC-OUT-02`: byte-for-byte repeat determinism (`NFR-002`) (`SV`; `BE`; `EV` full-suite).
* `AC-OUT-03`: `Decimal`, UTC `datetime`, `UUID`, `Enum`, `None` optionals, nested `BaseModel` (`SV`; `BE`; `EV` full-suite).
* `AC-OUT-04`: ASCII ESC `0x1b` escaped as `\u001b`, `0` raw ESC bytes (`SV`; `BE`; `EV` full-suite).
* `AC-OUT-05`: invalid data / non-finite floats → `0` bytes `stdout`, `exit_code=5` (`SV`; `BE`; `EV` full-suite).
* `AC-OUT-06`: `ResolvedFormat.HUMAN` custom/default rendering (`SV`; `BE`; `EV` full-suite).
* `AC-OUT-07`: legacy `--output json` → `exit_code=6`, `0` bytes `stdout` (`SV`; `BE`; `EV` full-suite).
* `AC-PKG-03b` `cliforge.output`: `test_output_import_isolated_from_frameworks` + `test_isolated_import` parametrization (`SV`); reproduced (`EV`).

### 4.3 `TC-004` — Structured Errors and Exit Codes (`tests/test_errors_and_exits.py`)

* `AC-ERR-01`: `0` bytes `stdout` + `cliforge.error.v1` to `stderr` on CLIForge-controlled failures (`SV`; `BE`; `EV`).
* `AC-ERR-02`: Golden Fixtures 2A/2B/2C byte-equality (`SV`, §5; `BE`; `EV` full-suite).
* `AC-ERR-03`: `SecretRedactor` `[REDACTED]`, traceback suppression unless `debug=True` (`SV`; `BE`; `EV` full-suite).
* `AC-ERR-04`: all 9 `ExitCode` values (`0,1,2,3,4,5,6,10,130`) and `ErrorCode` alignment (`SV`; `BE`; `EV` full-suite).
* `AC-ERR-05`: non-reserved `42` preservation, reserved collision `4` → `1` with `details.host_exit_code` (`SV`; `BE`; `EV` full-suite).
* `AC-ERR-06`: legacy mid-execution failure preserves prior `stdout` bytes (`SV`; `BE`; `EV` full-suite).
* `AC-PKG-03b` `cliforge.exit_codes` and `cliforge.errors`: `test_isolated_import` parametrization (`SV`); both reproduced (`EV`).

### 4.4 `TC-005` — Explicit Confirmation (`tests/test_confirmation.py`)

* `AC-CONF-01`–`AC-CONF-02`: prompts exclusively to `stderr`, reads `stdin`; `"y"`/`"yes"` proceeds; `"n"`/empty/EOF → `ExitCode.USER_CANCELLED` (`3`) (`SV`; `BE`; `EV` full-suite).
* `AC-CONF-03`: non-TTY without `--yes` → `ExitCode.CONFIRMATION_REQUIRED` (`4`), Golden Fixture 2A (`SV`; `BE`; `EV` full-suite).
* `AC-CONF-04`: `--yes` bypass in TTY and non-TTY, root/leaf dual position and leaf-overrides-root precedence (`OD-02` Option A) (`SV`; `BE`; `EV` full-suite).
* `AC-CONF-05`: argument/option validation (`exit_code=2`) precedes confirmation (`SV`; `BE`; `EV` full-suite).
* `AC-PKG-03b` `cliforge.confirmation`: `test_confirmation_module_import_is_framework_independent` (`SV`); reproduced (`EV`).

### 4.5 `TC-006` — Typer Adapter and Legacy Compatibility (`tests/test_typer_adapter.py`, `tests/test_legacy_compat.py`, `tests/test_typer_pinned_compat.py`)

* `AC-TYPER-01`: existing commands, nested `add_typer` groups, `--help` preserved (`SV`; `BE`; `EV` full-suite + `EV` help flag reproduction).
* `AC-TYPER-02`: root/leaf `--output`/`--yes` with leaf precedence (`SV`; `BE`; `EV` precedence probe + full-suite).
* `AC-TYPER-03` / `AC-TYPER-04`: legacy behavior under `--output auto`, coexistence of contract-enabled and legacy commands (`SV`; `BE`; `EV` full-suite + legacy passthrough smoke).
* `AC-TYPER-05`: host `typer.Exit` collision remapping per `AC-ERR-05` (`SV`; `BE`; `EV` full-suite).
* Centralized `cliforge.__all__` + PEP 562 lazy exports retained; four discovery exports appended under D-12 (`SV`; `EV` import-isolation and `__all__` reproduction).
* Accepted remediation baseline: `285 passed` / `92%` coverage at TC-006 R2; 37-case pinned suite unchanged (`RV`/`BE`); current full suite `346 passed` (`EV`).

### 4.6 `TC-007` — Non-Executing Command Discovery (`tests/test_discovery.py`)

* `AC-DISC-01`: `--cliforge-discover` canonical JSON to `stdout`, exit `0`, zero registered callbacks under ratified D-16 guarantee, even with `--output human`; root and leaf placement (`SV`; `BE`; `EV` 50×50 determinism, D-13 10-case matrix, D-16 50-parse counter probe).
* `AC-DISC-02`: Golden Fixture 3 byte-equality for CLI root, CLI leaf, and programmatic discovery (`SV`; `BE`; `EV` exact `f6a122e5…` across all three paths + installed-wheel smoke).
* `AC-DISC-03`: `envvar`-backed, sensitive-named, non-JSON-safe defaults → `default: null, default_redacted: true`; env never read; recursive schema-default redaction without schema mutation (`SV`; `BE`; `EV`).
* `AC-DISC-04`: `hidden=True` omitted by default, included with `include_hidden=True` (`SV`; `BE`; `EV`).
* `AC-DISC-05`: `commands[]` sorted by `path`, `global_options[]` in ratified D-9 fixture order, deterministic bytes (`SV`; `BE`; `EV` 50×50); D-9 vs ADR-0008 "sorted by name" wording discrepancy deferred as `F-R1-03`.
* `AC-PKG-03b` `cliforge.discovery`: `test_disc_import_isolation_subprocess` (`SV`); reproduced (`EV`).
* `TC-007` review lineage: R1 `APPROVED WITH FINDINGS` → Owner-ratified targeted remediation → R2 `APPROVED WITH FINDINGS` → Owner **ACCEPTED WITH FINDINGS** (§7).

## 5. Golden Fixtures and Six-Module `AC-PKG-03b`

### 5.1 All five CP-04 fixtures (`tests/fixtures/`, hashes `EV`-verified directly from working-tree files)

| Fixture | Bytes | SHA-256 | Verification status |
|---|---:|---|---|
| `result_deploy.golden.json` | 138 | `9c7d32584018c2ae6c956616aaeb18ca4445f7cd5788776c4b286f487c248061` | `EV` hash; byte-equality covered by `test_output_contracts.py` (`SV`/`BE`, full-suite `EV`) |
| `error_confirmation_required.golden.json` | 312 | `2205f453bf8cf6924c2320a277ed2dfc0cb0077d239fa3b23ed0a8047d31b2eb` | `EV` hash; byte-equality covered by `test_confirmation.py` / `test_errors_and_exits.py` (`SV`/`BE`, full-suite `EV`) |
| `error_unsupported_output.golden.json` | 324 | `205de3417ecf6bc09ccc9f28833f57acbc9c559b5b0f27936b5a119bc947a25c` | `EV` hash; byte-equality covered by `test_errors_and_exits.py` / `test_legacy_compat.py` (`SV`/`BE`, full-suite `EV`) |
| `error_output_validation.golden.json` | 368 | `e9a18ecde13206851cecc017d58f3ffc384936e0c1863ef2da424b9abb2b4f93` | `EV` hash; byte-equality covered by `test_errors_and_exits.py` (`SV`/`BE`, full-suite `EV`) |
| `discovery_svc_ctl.golden.json` | 1,973 | `f6a122e5f8c42b06582b6620cf0c3a693e624bc8cd98e370c629ee68d7da4a7c` | `EV` hash + `EV` byte-equality on CLI root, CLI leaf, programmatic, and installed-wheel discovery |

### 5.2 `AC-PKG-03b` — six core modules

| Module | Per-module unit test (`SV`) | Independent clean-subprocess check (`EV`) |
|---|---|---|
| `cliforge.core` | `tests/test_core_streams.py:403` | PASS — no `typer`/`click` |
| `cliforge.output` | `tests/test_output_contracts.py:550`; `tests/test_errors_and_exits.py:412` | PASS — no `typer`/`click` |
| `cliforge.exit_codes` | `tests/test_errors_and_exits.py:412` | PASS — no `typer`/`click` |
| `cliforge.errors` | `tests/test_errors_and_exits.py:412` | PASS — no `typer`/`click` |
| `cliforge.confirmation` | `tests/test_confirmation.py:437` | PASS — no `typer`/`click` |
| `cliforge.discovery` | `tests/test_discovery.py:869` | PASS — no `typer`/`click` |

Root import `import cliforge` also leaves `typer`, `click`, and `cliforge.adapters.typer` unloaded (`AC-PKG-03a`, `EV`). `AC-PKG-03c` is **not** part of `CP-04`; it is assigned to `CP-05` / `TC-008`.

## 6. Phase 1 Quality Gates (`AC-PKG-04`) and Supplementary Packaging Evidence

Commands (Phase 1 scope, `src tests`):
```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest --cov=cliforge --cov-report=term-missing
```

| Check | Result (R2 independent reproduction) | Provenance |
|---|---|---|
| Full pytest suite | `346 passed in 36.37s` (R1 baseline `334 passed`) | `BE` (Builder) + `EV` (R2) |
| Coverage | `91%` (1,282 statements, 116 missed; R1 `91%`) | `BE` + `EV` |
| `ruff check src tests` | `All checks passed!` (exit 0; 21 files checked) | `BE` + `EV` |
| `ruff format --check src tests` | `21 files already formatted` (exit 0; `--check` is read-only) | `BE` + `EV` |
| `mypy --strict src tests` | `Success: no issues found in 21 source files` (exit 0) | `BE` + `EV` |
| Per-suite counts | `test_discovery.py` 61; `test_typer_pinned_compat.py` 37; `test_typer_adapter.py` 58; `test_legacy_compat.py` 12; `test_package_foundation.py` 4 | `EV` |
| Golden Fixture 3 and determinism | byte-equal CLI root/leaf/programmatic; 50×50 runs single-unique output | `EV` |
| Import isolation and four public exports | all six modules; `discover_commands`, `DiscoveryDocument`, `CommandDescriptor`, `ParameterDescriptor` | `EV` |
| TC-006 regressions | output-format precedence, L2 teardown remap (`COMMAND_ERROR`, `host_exit_code:130`), depth-2 collision refusal, `ctx.params` non-leak | `EV` |
| Supplementary distribution build | wheel `68496cf4…9ea299b` (28,619 B), sdist `f3ca9ddc…90a3263` (232,758 B); `twine check` PASSED; 14 wheel members, `py.typed` + `discovery.py`, no tests/examples leakage; all 10 `.py` members byte-match working tree; isolated venv smoke `R2_WHEEL_SMOKE_PASS` | `EV` (R2 supplementary evidence only — **not** `CP-06` completion) |

No dependency declarations, build configuration, or package metadata changed (`pyproject.toml` hash `16ce9d15…` unchanged; `SV`/`RV`).

## 7. Independent Review and Owner Acceptance History

1. **`CP-03` (2026-12-25):** `TC-001` full independent review (`GLM-5.4`) `APPROVED`; `F-01` corrected and re-reviewed; documentation remediation re-reviewed (`Hy4.1 Flash`); Owner acceptance and `CP-03` closure `D-01`/`D-02` (`RV`). Carried residuals `INFO-01`, `INFO-02`, `I-02`–`I-08`, `N-01`–`N-03` remain as recorded in `cp-03/CP-03-CLOSURE-RECORD.md`.
2. **`TC-002`–`TC-005` (2026-12-25/26):** implementation, Builder validation, independent review/remediation cycles, and Owner acceptance preceded `TC-006`. **Evidence gap preserved:** the original independent review reports for `TC-002`–`TC-005` are not archived in the repository or in the available review artifact directories — their exact reviewer identities, finding inventories, and per-operation provenance are **`NOT VERIFIED`** and are not attributed to the TC-007 R2 reviewer. Their acceptance is established by the Owner's `CP-04` closure decision, working-tree source/tests (`SV`), and R2's reproduced full-suite and six-module isolation checks (`EV`).
3. **`TC-006` (2026-12-28):** R1 full review → F-01–F-06/F-08 remediation + F-04 artifact rebuild → R2 independent verification verdict `APPROVED` (0 BLOCKER, 0 MAJOR, 0 MINOR, 4 INFORMATIONAL; `F-07` deferred under D-5). Original R1/R2 report files are not archived in the repository (`NOT VERIFIED` for archival presence); the accepted post-remediation state is `SV`/`RV`/`BE` and its regression behaviors were re-reproduced by TC-007 R2 (`EV`).
4. **`TC-007` R1 (2026-12-28):** independent review verdict `APPROVED WITH FINDINGS` (0 BLOCKER, 1 MAJOR `F-R1-01`, 1 MINOR `F-R1-02`, 3 INFORMATIONAL `F-R1-03`/`F-R1-04`/`F-R1-05`), external report `cliforge-tc007-r1-verify/TC-007-R1-REVIEW-REPORT.md` (`SV`/`EV`). Owner ratified `F-R1-04`, directed targeted remediation of `F-R1-01`/`F-R1-02`.
5. **`TC-007` R2 (2026-12-29):** independent verification verdict `APPROVED WITH FINDINGS` (0 BLOCKER, 0 MAJOR, 0 MINOR, 1 INFORMATIONAL `F-R2-01`), external report `cliforge-tc007-r2-verify/TC-007-R2-REVIEW-REPORT.md`; all three ratified findings resolved/conformant; whole-tree differential confirmed exactly three remediation files changed (`SV`/`EV`).
6. **Owner acceptance (`TC-007`, 2026-12-29):** `ACCEPT TC-007 WITH FINDINGS`, retaining `F-R2-01` as non-blocking INFORMATIONAL; no further remediation authorized (`RV`).
7. **`CP-04` closure (`[OWNER-APPROVED]`, 2026-12-29 `America/Bogota`):** Owner closed `CP-04` — Protocol Integration based on accepted `TC-002`–`TC-007` evidence (`RV`).

## 8. Accepted Findings and Retained Residuals

| Finding / observation | Closure disposition | Blocking? |
|---|---|---|
| `F-R1-01` (injected destination `cliforge_discover`; host `discover` preservation) | Resolved and accepted by R2 and Owner (`SV`/`EV`/`RV`) | No |
| `F-R1-02` (lone-application metadata resolution) | Resolved and accepted by R2 and Owner (`SV`/`EV`/`RV`) | No |
| `F-R1-04` (lone missing required argument) | Ratified behavior verified: exit `2`, `0` stdout bytes, `VALIDATION_ERROR` envelope (`EV`/`RV`) | No |
| `F-R2-01` (F-R1-04 test accepts `{USAGE_ERROR, VALIDATION_ERROR}` rather than pinning exact classification) | INFORMATIONAL — retained as non-blocking test-assertion precision issue; runtime classification verified as `VALIDATION_ERROR`; no remediation authorized | No |
| `F-R1-03` (`global_options` D-9 fixture order vs ADR-0008/AC-DISC-05 "sorted by name" wording) | Deferred documentation discrepancy under D-9; no documentation modification authorized | No |
| `F-R1-05` (uncommitted working-tree drift vs HEAD: `test_package_foundation.py` HEAD blob vs working tree; `adapters/__init__.py` tracked modification) | Historical repository drift acknowledged and untouched; no cleanup or Git reconciliation authorized | No |
| Lone CLI `commands: []` (`commands: ["only"]` for programmatic discovery) | Pre-existing behavior, unchanged from reviewed TC-007 baseline (D-10 resolution); not newly fixed and not reopened | No |
| `F-07` (TC-006 docs `name`/`version` discrepancy) | Deferred under D-5; not remediated in this closure | No |
| CP-03-carried residuals (`INFO-01`, `INFO-02`, `I-02`–`I-08`, `N-01`–`N-03`) | Retained as recorded in `cp-03/CP-03-CLOSURE-RECORD.md`; not silently marked resolved | No |
| TC-002–TC-005 original review-report archival status | **`NOT VERIFIED`** — preserved as an evidence gap; not attributed to later reviewers | No |

None of these residuals reopens `TC-007` or blocks `CP-04` closure.

## 9. Deferred Work (Explicitly Outside This Closure)

* **`CP-05` / `TC-008`:** conformance and Hypothesis property suites, real OS subprocess suite, comprehensive architecture-boundary regression suite (`AC-PKG-03c`), and documentation consistency / defect-triage suite. **Not authorized.**
* **`CP-06` / `TC-009`:** compatibility matrix (`OD-01` Tier-1 Linux/macOS × Python `3.11`–`3.13`; Windows Tier-2 best-effort in `v0.1`), Tier-1 CI execution evidence, reference example `examples/task_runner_cli.py`, final `README.md`, and complete distribution-readiness work. Supplementary wheel/sdist/Twine checks executed during R2 are evidence only, **not** `CP-06` completion or authorization.
* **Clean-environment wheel installation and cross-platform verification:** governed by later checkpoint requirements.
* **`OD-04`:** no PyPI reservation, upload, or publication is authorized.

## 10. Explicit Authorization Boundary

* **`CP-04`:** **CLOSED — OWNER-APPROVED** (2026-12-29 `America/Bogota`).
* **`TC-002`–`TC-007`:** accepted implementation scope for `CP-04` (local working-tree baseline, not committed/remote `main`).
* **`TC-007`:** **ACCEPTED WITH FINDINGS**.
* **`F-R2-01`:** INFORMATIONAL — retained, non-blocking.
* **`CP-05`:** not closed. **`TC-008`:** **NOT AUTHORIZED** — requires a separate Project Owner decision.
* **`CP-06` / `TC-009`:** not authorized.
* **No release, publication, PyPI reservation, Git operation, or remote integration is implied.**
* `OD-01`–`OD-04` and `ADR-0001`–`ADR-0010` remain unchanged. No closure commit SHA is claimed; the Project Owner retains all commit authority.
