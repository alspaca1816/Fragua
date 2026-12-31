# CP-05 Closure Record — MVP Acceptance

* **Checkpoint:** `CP-05` — MVP Acceptance
* **Associated Task Card:** `TC-008` (Batch 7 — Conformance Helpers, Property/Subprocess Suites, and Full Core-Boundary Regression Suite)
* **Closure Date:** 2026-12-30 (`America/Bogota`)
* **Repository:** `alspaca1816/Fragua` (`https://github.com/alspaca1816/Fragua`)
* **Governance Status:** **`CP-05 CLOSED — OWNER-APPROVED`**
* **Owner-Approved Baseline:** the local uncommitted working tree reviewed by the Builder and the independent TC-008 R1 reviewer; HEAD / `origin/main` remain at `ccdaf4828ee1551bbf6b98d6769132b045311a6c` (unchanged). No closure commit SHA is invented or claimed; the Project Owner retains all commit authority.
* **Canonical precedent:** `cp-04/CP-04-CLOSURE-RECORD.md` (structure and evidence terminology retained).

## Evidence Terminology and Provenance

* **`BE` — Builder Evidence:** operation or command executed by the Builder, supported by the Builder's implementation report.
* **`SV` — Source Verified:** inspection of source, tests, fixtures, or configuration establishes the stated property.
* **`RV` — Repository Verified:** Git repository state, hashes, or recorded Owner decisions establish the stated property.
* **`EV` — Execution Verified:** the independent TC-008 R1 reviewer actually executed the relevant operation and observed its result.
* **`NOT VERIFIED`:** evidence is unavailable, incomplete, or inconclusive. Evidence provenance is **never upgraded** merely because a result appears in this closure record or in a passing aggregate test suite.

**Independent R1 report:** `C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-tc008-r1-verify\TC-008-R1-REVIEW-REPORT.md` (external review artifact, not committed to the repository; `RV` path reference / `BE` content origin, with its independently reproduced checks classified `EV` below). Reviewer verification artifacts in the same directory (`verify_hashes.py`, `probe.py`–`probe4.py`, `probe_bulk.py`, `breakstats.py`, `provenance.py`, `lockcheck.py`) are the reproduction evidence for the hash, probe, and provenance results cited here.

**Execution environment (`EV`):** Windows, Python `3.14.5`. Tier-1 Linux/macOS and Python `3.11`–`3.13` matrix evidence does not exist and is deferred to `CP-06` / `TC-009` (§E, §G).

## A. Decision and Checkpoint Status

The Project Owner's **TC-008 acceptance** and the **CP-05 closure authorization** are two separate governance decisions, both recorded here as authoritative (`RV`):

1. **TC-008 acceptance (`ACCEPTED WITH FINDINGS — OWNER-RATIFIED`, 2026-12-30 `America/Bogota`):** following Independent Technical Review R1 (verdict **`APPROVED WITH FINDINGS`**), the Project Owner ratified `TC-008` as `ACCEPTED WITH FINDINGS`. Acceptance does **not** mean the findings were fixed, resolved, or waived; all `11` findings are retained individually (§D). No finding remediation is authorized.
2. **CP-05 closure (`[OWNER-APPROVED]`, 2026-12-30 `America/Bogota`):** a separate Owner decision authorizes `CP-05 CLOSED — OWNER-APPROVED`, conditional on verification that the closure evidence is complete and consistent. That verification is documented in §B–§F; all closure predicates passed.

| Item | Status |
|---|---|
| `CP-03` | `CLOSED — OWNER-APPROVED` (2026-12-25; `cp-03/CP-03-CLOSURE-RECORD.md`) |
| `CP-04` | `CLOSED — OWNER-APPROVED` (2026-12-29; `cp-04/CP-04-CLOSURE-RECORD.md`) |
| `TC-007` | `ACCEPTED WITH FINDINGS` (historical, preserved unchanged) |
| `TC-008` | `ACCEPTED WITH FINDINGS — OWNER-RATIFIED` (2026-12-30) |
| `CP-05` | **`CLOSED — OWNER-APPROVED`** (2026-12-30, conditional predicates verified) |
| `CP-06` | **`NOT AUTHORIZED`** |
| `TC-009` | **`NOT AUTHORIZED`** |
| `OD-04` publication prohibition | **Unchanged** — no PyPI reservation, upload, or publication |

**Explicit limits:** this closure authorizes **only** the creation of this canonical record and the corresponding status entry in `docs/TESTING.md`. No implementation change, no finding remediation, no Git operation, no later Task Card authorization, and no PyPI action is authorized by this decision.

## B. TC-008 Implementation Scope and Integrity

### B.1 The eight authorized paths (final hashes and byte counts)

Values below are from the TC-008 implementation report; the independent R1 reviewer verified **all `16` authorized/protected file hashes (`16/16 OK`, `0` mismatches) and all `5` golden fixtures** directly from working-tree files (`EV`; `verify_hashes.py`).

| Authorized path | Bytes | SHA-256 |
|---|---:|---|
| `src/cliforge/testing.py` | 24,474 | `bd592c03960801e625aee00db6e3469509dd1a59b3ee4185ef5b6c7e5198b14d` |
| `src/cliforge/__init__.py` | 3,137 | `0ffb3d3a350be7d34ce008b6268736b6a7b75836532503431136a07ef6070dd0` |
| `tests/test_conformance.py` | 24,085 | `ac9dacd6a51523ce412278fb62dff0547d9e3d45dbc9d16b4e2e1b9408a24c1e` |
| `tests/test_determinism_properties.py` | 7,020 | `8eb4c2bb2f9e320c57cca82315d5eb2ccb7a52545ac2a0cbf961c3b2f57e82c4` |
| `tests/test_subprocess.py` | 6,439 | `98b155b51fd81878afa895f995a29cd142a544ad277099db162e072260113d75` |
| `tests/test_architecture_boundaries.py` | 5,540 | `8924a02f9202530e54b358041aa24a4d3d6b37783540ce3a6c695f4a5bca8233` |
| `tests/test_docs_consistency.py` | 16,724 | `d7cb547e0cfb0838b0a41ea466eb486d0a60c1d6b6b4bcbf089d59b0bc5327fe` |
| `tests/test_typer_adapter.py` | 38,331 | `e7d727ce43892bac378be5c50a99bf150d7af20342e15a3071eae3b808ec869c` |

Protected TC-007 baselines verified unchanged (`EV`): `src/cliforge/adapters/typer.py` (44,986 B, `4c7be7dc…808e2`), `src/cliforge/discovery.py` (21,394 B, `4a94dd18…06a611`), `tests/test_discovery.py` (44,955 B, `e133f1b7…dbc96322`). All five golden fixtures verified unchanged (`EV`; full hashes in `cp-04/CP-04-CLOSURE-RECORD.md` §5.1, re-verified by R1).

### B.2 B1 exception — `tests/test_typer_adapter.py` declaration-only change (`EV`)

* The change is **exactly the six authorized `EXPECTED_ALL` declaration lines** (`"StreamHarness"`, `"assert_clean_error_streams"`, `"assert_discovery_document"`, `"assert_json_error"`, `"assert_json_result"`, `"assert_no_raw_ansi"`); delta `+165` bytes (38,331 → from 38,166).
* Removing those six lines reconstructs the exact pre-TC-008 baseline: **38,166 bytes, SHA-256 `42dde0fc73abb36ba7e2bc34b7ba32a1f730294d64cf3ef18fba3727688c819c`** — byte-for-byte match.
* No test assertions, imports, fixtures, or other test logic changed.

### B.3 Public export surface and lazy exports (`SV`/`EV`)

* `cliforge.__all__` carries **exactly `42` names**: `__version__` first, then the uppercase group sorted, then the lowercase group sorted (`# noqa: RUF022` retained). The original `36` exports are preserved unchanged; the six new testing exports occupy their ratified alphabetical positions. The complete 42-name inventory is pinned by `EXPECTED_ALL` in `tests/test_typer_adapter.py` (strict-equality assertion) and was verified by R1.
* `cliforge.testing.__all__` = the six ratified names.
* PEP 562 lazy adapter exports are preserved (`_LAZY_EXPORTS` unchanged: `CLIForge`, `CLIForgeConfigurationError`, `adapt_typer`); bare `import cliforge` and `import cliforge.testing` load neither `typer`, `click`, nor `pytest` (`EV`, isolated `-I -B` child import).

### B.4 Generated `.hypothesis/` artifact (`SV`/`RV`)

The Hypothesis test database directory `.hypothesis/` was generated by the property-suite runs. It contains **`15` generated files** (`constants/`, `examples/` (0 files), `unicode_data/`, and Hypothesis's own internal `.gitignore`). It was **not cleaned, not committed, and remains untouched** by the Builder and the independent reviewer; it is self-ignored by that internal `.gitignore` and therefore absent from `git status --porcelain`.

## C. Independent Verification and Phase 1 Evidence

Independent TC-008 R1 review verdict: **`APPROVED WITH FINDINGS`** (`EV` for all reproduced results below; full detail in the R1 report).

| Check | Result | Provenance |
|---|---|---|
| Full pytest suite | **`467 passed`** | `BE` (Builder) + `EV` (R1 independent reproduction) |
| Coverage | **`91%`** total (1,639 statements, 143 missed); `testing.py` **`92%`** | `BE` + `EV` |
| `ruff check src tests` | exit `0` | `BE` + `EV` |
| `ruff format --check src tests` | exit `0` (27 files) | `BE` + `EV` |
| `mypy --strict src tests` | exit `0` (27 files) | `BE` + `EV` |
| `pytest --cov=cliforge --cov-report=term-missing` | exit `0` | `BE` + `EV` |

Per-suite counts preserved from the independently reproduced run (`EV`; each matches the Builder report):

| Suite | Passed |
|---|---:|
| `test_conformance.py` | 65 |
| `test_determinism_properties.py` | 29 |
| `test_subprocess.py` | 6 |
| `test_architecture_boundaries.py` | 9 |
| `test_docs_consistency.py` | 12 |
| `test_typer_adapter.py` | 58 |
| `test_core_streams.py` | 15 |
| `test_output_contracts.py` | 74 |
| `test_errors_and_exits.py` | 58 |
| `test_confirmation.py` | 26 |
| `test_legacy_compat.py` | 12 |
| `test_discovery.py` | 61 |
| `test_typer_pinned_compat.py` | 37 |
| `test_package_foundation.py` | 4 |
| `test_typer_smoke.py` | 1 |
| **Total** | **467** |

**Accepted Phase 1 matrix** (`SV`/`BE`/`EV` as marked):

* `AC-TEST-01`–`AC-TEST-04`: **PASS** (`SV` assertions inspected; full-suite `EV`).
* `AC-PKG-03c`: **PASS** — comprehensive 6-module boundary suite passes (`SV`/`EV`).
* `AC-PKG-04` Phase 1: **PASS** — all four gates exit `0` (`EV`).
* Documentation consistency T1–T7: **PASS** (`SV`/`EV` full-suite).
* Public exports (42-name `__all__`, lazy registry, import isolation): **PASS** (`EV`).
* B1 scope (declaration-only `EXPECTED_ALL` change): **PASS** (`EV`, §B.2).
* Final TC-008 R1 review: **0 BLOCKER, 0 MAJOR** findings.

**Scope qualification:** this matrix records **Phase 1 (`src tests`) completion only**. It does **not** imply that every criterion in the repository has passed: `AC-DIST-01`–`AC-DIST-04`, clean-environment installation evidence, the reference example, final `README`, the `OD-01` Tier-1 matrix, and Phase 2 gates remain **deferred to `CP-06`** and are not claimed as passed (§G).

## D. Complete TC-008 R1 Finding Register

All `11` findings from Independent Technical Review R1 are individually registered. Because earlier task reviews used similar short identifiers (notably TC-007 R1, whose short IDs `F-R1-01`–`F-R1-05` refer to **different** findings), the canonical references here are **task-scoped** (`TC-008/R1/…`); short forms are shown for cross-reference to the R1 report only. No identifier is renamed, merged, or reused as though it referred to a different finding.

| Finding (task-scoped) | Severity | Class | Location |
|---|---|---|---|
| `TC-008/R1/F-R1-01` (`F-R1-01`) | MINOR | Test-quality weakness | `tests/test_subprocess.py::test_child_real_pipe_closed_by_consumer` |
| `TC-008/R1/F-R1-02` (`F-R1-02`) | MINOR | Test-quality weakness | `tests/test_docs_consistency.py::test_t7_self_policing_ast_no_exclusions` |
| `TC-008/R1/F-R1-03` (`F-R1-03`) | MINOR | Test-quality weakness | `tests/test_docs_consistency.py::_cp05_evidence_present` |
| `TC-008/R1/F-R1-04` (`F-R1-04`) | MINOR | Contract-edge weakness | `src/cliforge/testing.py` — `assert_json_error` category and `_validate_parameters` kind |
| `TC-008/R1/F-R1-05` (`F-R1-05`) | MINOR | Contract-edge weakness | `src/cliforge/testing.py::assert_json_error` host-exit path |
| `TC-008/R1/F-R1-06` (`F-R1-06`) | MINOR | Contract-edge weakness | `src/cliforge/testing.py::assert_no_raw_ansi` human mode |
| `TC-008/R1/F-R1-07` (`F-R1-07`) | MINOR | Contract-edge weakness | `src/cliforge/testing.py::_validate_commands` |
| `TC-008/R1/F-R1-08` (`F-R1-08`) | INFORMATIONAL | Environment limitation | Primary venv has incomplete Hypothesis; mixed environment used |
| `TC-008/R1/F-R1-09` (`F-R1-09`) | INFORMATIONAL | Observation | `tests/test_conformance.py` test-side code tables |
| `TC-008/R1/F-R1-10` (`F-R1-10`) | INFORMATIONAL | Observation | `tests/test_docs_consistency.py` T6 textual pinning |
| `TC-008/R1/F-R1-11` (`F-R1-11`) | INFORMATIONAL | Observation | Determinism suite requires secondary Hypothesis |

**Factual descriptions** (as established by the R1 review):

* **`TC-008/R1/F-R1-01`:** The closed-pipe child exits `120` on the reviewed Windows run with an `INTERNAL_ERROR` envelope and an `OSError: [Errno 22] Invalid argument` while flushing `sys.stdout`. The test checks absence of traceback/`BrokenPipeError` but does not assert the expected broken-pipe classification.
* **`TC-008/R1/F-R1-02`:** The T7 AST self-policing guard is weaker than ideal against alias or dynamic-marker bypasses. No active bypass was found.
* **`TC-008/R1/F-R1-03`:** `_cp05_evidence_present()` checks file existence and `__all__`, but does not explicitly verify criterion-to-test mapping.
* **`TC-008/R1/F-R1-04`:** Malformed unhashable values, including a list used as a category or parameter kind, can raise `TypeError` rather than the contract's expected `AssertionError`.
* **`TC-008/R1/F-R1-05`:** The host-exit path lacks adequate non-boolean integer and `0`–`255` range validation. The reviewer reproduced malformed values including `exit_code: 1`, `host_exit_code: true`, and negative or greater-than-`255` preserved values.
* **`TC-008/R1/F-R1-06`:** The human-mode ANSI scanner accepts single-character C1 control introducers such as U+009B and U+009D because it scans ESC introducers only.
* **`TC-008/R1/F-R1-07`:** Group descriptors containing JSON/confirmation metadata are not cross-checked, and duplicate parameter names are permitted.
* **`TC-008/R1/F-R1-08`:** The primary `cliforge-tc001-venv` has an incomplete Hypothesis `6.173.3` installation (`hypothesis/internal/conjecture/optimiser.py` missing). The review used the complete already-inspected secondary environment through process-level `PYTHONPATH`. No environment repair or installation occurred.
* **`TC-008/R1/F-R1-09`:** Test-side code tables are independent copies; production consistency checks exist elsewhere in T3. This is an observation, not a blocker.
* **`TC-008/R1/F-R1-10`:** T6 uses textual pinning. This is an observation, not a blocker.
* **`TC-008/R1/F-R1-11`:** The determinism suite depends on the complete secondary Hypothesis environment; recorded as an environment limitation/observation, not a product defect.

**Totals:** **7 MINOR, 4 INFORMATIONAL, 0 BLOCKER, 0 MAJOR.**

**Disposition:** the Owner accepted `TC-008` with these findings. All `11` are recorded as **`RETAINED — ACCEPTED, NOT REMEDIATED`**. None is described as resolved, fixed, closed, or waived, and none is newly authorized for remediation. Any remediation would require a separate Owner authorization.

## E. Environment and Platform Qualification

The following limits are preserved explicitly; **no Tier-1 cross-platform or clean-environment evidence is claimed**:

* Independent reproduction was on **Windows with Python `3.14.5`** — **Tier 2 only** under `OD-01`.
* **Linux was not tested. macOS was not tested.**
* **Python `3.11`–`3.13` were not tested.**
* The primary Hypothesis environment was incomplete (`optimiser.py` missing, reproduced `EV`); a complete secondary environment (`cliforge-tc002-mypy-validation-20261225-k31-01`) was used through **process-level `PYTHONPATH`**.
* All dependency versions matched `uv.lock` exactly (hypothesis `6.173.3`, pydantic `2.14.4`, typer `0.29.3`, pytest `9.2.0`, pytest-cov `7.1.0`, coverage `7.18.0`, ruff `0.17.7`, mypy `2.4.1`); `cliforge` resolved from the working tree `src/`. The **mixed-environment workflow remains a reproducibility limitation** (`TC-008/R1/F-R1-08`).
* **No dependency installation, synchronization, repair, or upgrade was performed** by the reviewer or by this closure.

## F. Repository Integrity and Preserved Historical Evidence

Independently reviewed repository snapshot (`RV`/`EV`):

* Branch `main`; HEAD and `origin/main` both `ccdaf4828ee1551bbf6b98d6769132b045311a6c` (unchanged throughout the review; no fetch performed).
* **27 porcelain entries at review time:** 4 modified tracked paths (`docs/TESTING.md`, `src/cliforge/__init__.py`, `src/cliforge/adapters/__init__.py`, `tests/test_package_foundation.py`) and 23 untracked paths (including the six TC-008-created paths; `tests/test_typer_adapter.py` is untracked-but-pre-existing).
* **No staged changes.** **No claim is made that the working tree is clean.** Pre-existing tracked diffs and untracked artifacts were preserved.
* `.hypothesis/` remained untouched by the independent reviewer (§B.4).

**Preserved historical archival limitation:** independent review reports for `TC-002` through `TC-005` remain **`NOT VERIFIED / UNARCHIVED`**. Their existence is not inferred, not reconstructed, and the archival gap is **not** marked resolved by this closure.

**Preserved prior findings and dispositions** — carried exactly as their own historical records state (source: `cp-04/CP-04-CLOSURE-RECORD.md` §8), with no reinterpretation and no identifier conflation with the TC-008 R1 register in §D:

| Historical item | Disposition (preserved from CP-04 record) |
|---|---|
| `F-R2-01` (TC-007 R2) | INFORMATIONAL — retained as non-blocking test-assertion precision issue |
| `F-R1-03` (TC-007 R1 short ID) | Deferred documentation discrepancy under `D-9` (`global_options` order vs ADR-0008 wording) |
| `F-R1-05` (TC-007 R1 short ID) | Historical uncommitted working-tree drift acknowledged and untouched |
| `F-07` (TC-006) | Deferred under `D-5` |
| `D-9` / `D-5` | Ratified decisions preserved in their original contexts |
| Lone CLI `commands: []` (programmatic `commands: ["only"]`) | Pre-existing behavior, unchanged from the reviewed TC-007 baseline (D-10 resolution) |
| CP-03-carried residuals (`INFO-01`, `INFO-02`, `I-02`–`I-08`, `N-01`–`N-03`) | Retained as recorded in `cp-03/CP-03-CLOSURE-RECORD.md` |

**Identifier-collision caution (restated):** the short IDs `F-R1-01`–`F-R1-05` of TC-007 R1 and the short IDs `F-R1-01`–`F-R1-11` of TC-008 R1 denote **different findings**. Only the task-scoped `TC-008/R1/…` form is canonical in this record.

## G. Explicitly Deferred Work

**CP-05 closure does not close or satisfy `CP-06`.** The following remain outside the completed scope and must never be presented as passed:

* `AC-DIST-01` through `AC-DIST-04`.
* Clean-environment installation evidence.
* Final examples (`examples/task_runner_cli.py`), `README` work, and the compatibility workflow/matrix.
* `OD-01` Tier-1 Linux/macOS × Python `3.11`–`3.13` evidence (Windows remains Tier-2 best-effort in `v0.1`).
* Phase 2 quality gates (`src tests examples` scope, build/Twine commands).
* `TC-009` and all subsequent work.
* PyPI reservation or publication under `OD-04`.

## H. Explicit Authorization Boundary

* **`CP-05`:** **CLOSED — OWNER-APPROVED** (2026-12-30 `America/Bogota`).
* **`TC-008`:** **ACCEPTED WITH FINDINGS — OWNER-RATIFIED**; all `11` R1 findings **RETAINED — ACCEPTED, NOT REMEDIATED**.
* **`CP-06` / `TC-009`:** **NOT AUTHORIZED** — requires a separate Project Owner decision.
* **No finding remediation is authorized** by the acceptance or by this closure.
* **No release, publication, PyPI reservation, Git operation, or remote integration is implied.**
* `OD-01`–`OD-04` and `ADR-0001`–`ADR-0010` remain unchanged. No closure commit SHA is claimed; the Project Owner retains all commit authority.
