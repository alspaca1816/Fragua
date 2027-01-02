# J-3 Step 4 — Final-Head Compatibility CI Evidence (R1)

* **Record:** `cp-06/evidence/J3-STEP4-FINAL-HEAD-CI-EVIDENCE-R1.md` (new, dated, append-oriented evidence record)
* **Date:** 2027-01-02 UTC (2027-01-01 `America/Bogota`) · **Timezone of run:** UTC; Bogotá local interval January 1, 2027, 19:14:09–19:15:00 (UTC−05:00)
* **Scope:** durable record of the automatically triggered Compatibility workflow run that executed after the Owner-authorized four-commit publication (J-3 Step 3). This record is evidence only; it authorizes nothing.
* **Evidence classification:** `VERIFIED` = independently read from GitHub API metadata and all ten raw job logs; `DERIVED` = logical consequence of VERIFIED evidence.

## 1. Workflow identity and run metadata (VERIFIED)

| Property | Recorded value |
|---|---|
| Repository | `alspaca1816/Fragua` |
| Workflow | `Compatibility` (`.github/workflows/compatibility.yml`) |
| Run ID | `53221420749` |
| Run URL | `https://github.com/alspaca1816/Fragua/actions/runs/53221420749` |
| Event | `pull_request` |
| Run attempt | `1` |
| Head SHA | `3650b7a0e241877dd5ba693dc2106742cb3e33d9` |
| Head branch | `validation/g4-b-hosted-posix-2026-12-31` |
| PR association | PR #1 (`https://github.com/alspaca1816/Fragua/pull/1`) — head updated `fe608a6` → `3650b7a` by the authorized push |
| Created | `2027-01-02T00:14:09Z` |
| Run started | `2027-01-02T00:14:09Z` |
| Completed / updated | `2027-01-02T00:15:00Z` |
| Conclusion | **`failure`** |
| Jobs | 10 (6 Tier-1 POSIX, 1 forward-compat 3.14, 3 Windows Tier-2) |
| Triggering actor | `alspaca1816` (push); no manual dispatch or rerun |

## 2. Ten-job inventory (VERIFIED)

| Job ID | Job name | Started (UTC) | Completed (UTC) | Pytest result | Conclusion |
|---|---|---|---|---|---|
| `164812742493` | Tier 1 compatibility (ubuntu-latest, Python 3.11) | 00:14:13 | 00:14:35 | `2 failed, 487 passed` (11.83s) | failure |
| `164812742496` | Tier 1 compatibility (ubuntu-latest, Python 3.12) | 00:14:13 | 00:14:39 | `2 failed, 487 passed` (14.17s) | failure |
| `164812742621` | Tier 1 compatibility (ubuntu-latest, Python 3.13) | 00:14:13 | 00:14:38 | `2 failed, 487 passed` (13.82s) | failure |
| `164812742630` | Tier 1 compatibility (macos-latest, Python 3.11) | 00:14:14 | 00:14:49 | `2 failed, 487 passed` (19.22s) | failure |
| `164812742495` | Tier 1 compatibility (macos-latest, Python 3.12) | 00:14:13 | 00:14:51 | `2 failed, 487 passed` (18.58s) | failure |
| `164812742533` | Tier 1 compatibility (macos-latest, Python 3.13) | 00:14:13 | 00:14:33 | `2 failed, 487 passed` (9.63s) | failure |
| `164812742449` | Forward compatibility (ubuntu-latest, Python 3.14; non-blocking) | 00:14:12 | 00:14:34 | `2 failed, 487 passed` (9.67s) | failure (non-blocking cell) |
| `164812742468` | Tier 2 best-effort (windows-latest, Python 3.11) | 00:14:12 | 00:15:00 | `26 failed, 463 passed` (23.31s) | failure |
| `164812742535` | Tier 2 best-effort (windows-latest, Python 3.12) | 00:14:13 | 00:14:51 | `26 failed, 463 passed` (17.14s) | failure |
| `164812742272` | Tier 2 best-effort (windows-latest, Python 3.13) | 00:14:13 | 00:14:44 | `26 failed, 463 passed` (13.43s) | failure |

## 3. Pipeline-stage evidence (VERIFIED — identical in all ten jobs)

* Steps 1–8 **success**: Set up job; Check out repository; Set up Python; Set up uv; **Synchronize locked development environment** (`uv sync --locked --dev`); **Lint** (`uv run ruff check src tests examples`); **Check formatting** (`uv run ruff format --check src tests examples`); **Type-check** (`uv run mypy --strict src tests examples`).
* Step 9 **Run test suite** (`uv run pytest --cov=cliforge --cov-report=term-missing`): **failure** — `##[error]Process completed with exit code 1.`
* Subsequent steps **skipped**: Build distributions; Validate distribution metadata (`twine check`); Verify installed wheel in an isolated environment (Tier-1 jobs). **This run did not test distribution building or isolated-wheel installation at head `3650b7a`.** No upload-artifact, publication, or secrets usage occurred.

## 4. The two exact failed tests and assertion causes (VERIFIED — identical in all ten jobs)

1. `tests/test_compatibility_matrix.py::test_documented_tier1_policy_agrees_with_ci_matrix` — `AssertionError: docs/COMPATIBILITY.md 'Baseline Linux' row must have five cells`
2. `tests/test_compatibility_matrix.py::test_policy_documents_tier2_forward_compat_and_unverified_status` — `AssertionError: docs/COMPATIBILITY.md must not claim untested combinations are verified`

No other pytest failures occurred in any POSIX job. Each Windows job failed additionally on exactly the 24 pre-existing `CI-WINDOWS-01` tests (below).

## 5. Six Tier-1 POSIX cells (VERIFIED)

All six Tier-1 cells reported **the same two documentation/test-contract failures** and no other failure: Ubuntu 3.11/3.12/3.13 and macOS 3.11/3.12/3.13 each `2 failed, 487 passed`. **No Tier-1 cell passed at head `3650b7a`.** Ubuntu Python `3.14` (forward-compatibility, non-blocking) likewise `2 failed, 487 passed`.

## 6. Windows Tier-2 results and separation from `CI-WINDOWS-01` (VERIFIED)

Each Windows job: `26 failed, 463 passed` = the **2 shared documentation/test-contract failures** (§4) **+ 24 existing `CI-WINDOWS-01` failures**: 23 LF/CRLF golden-fixture mismatches (`carriage return in JSON payload` / `b'...\n' == b'...\r\n'` across `test_confirmation`, `test_conformance`, `test_discovery`, `test_errors_and_exits`, `test_legacy_compat`, `test_output_contracts`, `test_typer_adapter`) and 1 `tests/test_subprocess.py::test_child_real_pipe_closed_by_consumer` (`assert 120 == 1`). The 24 `CI-WINDOWS-01` failures are **not** new regressions from this remediation or from the published commits (they were already present in run `53068257076` at `fe608a6` with the same counts, 24 failed / 465 passed) and are **not** folded together with the two documentation failures. Windows remains Tier-2 best-effort under `OD-01`; `CI-WINDOWS-01` remains OPEN as a separate disposition.

## 7. Root-cause classification (VERIFIED)

`tests/test_compatibility_matrix.py` was byte-identical between `fe608a6` and `3650b7a`. Commit `a1a5655` (DOC-1A) reconciled `docs/COMPATIBILITY.md` §3 from the historical five-column `[UNVERIFIED]` table to a four-column attributed-evidence table, removed the blanket "no platform … claimed as tested or verified" and "transition from `[UNVERIFIED]` to `[REPO-VERIFIED]` **only after**" sentences, and split the forward row — without updating the guarding tests. The failures are **documentation/test-contract drift**, **not** evidence of a G4 runtime regression: lint, format, and strict type-check passed in every job, and the 487 passing tests per POSIX cell include the full runtime/protocol suites. Build/`twine`/isolated-wheel stages were never reached, so this run makes no statement about packaging at `3650b7a`.

## 8. Comparison with previous successful run `53068257076` at `fe608a6` (VERIFIED)

| | Run `53068257076` | Run `53221420749` |
|---|---|---|
| Head | `fe608a6ae8c35e65d79c5a621255aef2392fc406` | `3650b7a0e241877dd5ba693dc2106742cb3e33d9` |
| Conclusion | `success` | `failure` |
| Six Tier-1 POSIX cells | `489 passed / 0 failed / 0 skipped` each | `2 failed / 487 passed` each |
| Ubuntu 3.14 | `489 passed` | `2 failed / 487 passed` |
| Windows Tier-2 (per job) | `24 failed / 465 passed` (`CI-WINDOWS-01`) | `26 failed / 463 passed` (2 doc + `CI-WINDOWS-01`) |
| Build / `twine` / isolated wheel | executed and passed | skipped |

Run `53068257076` remains the historical success it was; its results are attributed **only** to `fe608a6` and are not transferred to `3650b7a` or any later head.

## 9. Raw log inventory (VERIFIED — external retention)

Raw job logs are **externally retained** at `C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-ci-posix-01\j3step5-logs\` (not copied into Git). Each log was confirmed to correspond to this run: job name and head SHA `3650b7a0e241877dd5ba693dc2106742cb3e33d9` appear in every log. Secret/credential pattern scan: **0 hits** across all ten logs.

| Job ID | Filename | Size (bytes) | SHA-256 |
|---|---|---:|---|
| `164812742493` | `164812742493.log` | 37,710 | `0808de8ec91ed2931136fd4eecd21656f56c4fa00b57da32e51aed9686b1f380` |
| `164812742496` | `164812742496.log` | 37,499 | `6416ed3407a42fd3b44ce8432871dc93a74835d0c23193cebd886dc6bbfb8cfa` |
| `164812742621` | `164812742621.log` | 37,496 | `e0299c619cb0e3758270618711aa2e951cac6f65484451593a31bf9a8ec2c02c` |
| `164812742630` | `164812742630.log` | 36,765 | `535457f495a7f20f49a3f1992ae781ba0a0791e3dd6304b9f65033b3e8ac9dce` |
| `164812742495` | `164812742495.log` | 36,589 | `881816131ab644a349a7bb1488675bb70fa245805f2a48662c467472a1cafd70` |
| `164812742533` | `164812742533.log` | 36,587 | `0403081ff557dbfb353c3d50e950eedb76f2a7876d3cc96a32847334ebbf1cf0` |
| `164812742449` | `164812742449.log` | 37,541 | `7d280a8c86bf21fb6cd7f95300dff91484d8f83778b5df66e9e478ee44554840` |
| `164812742468` | `164812742468.log` | 172,111 | `166cd9521cbe9b84fd88f46cde2cd2a6f52016ddd04e7114cd90b38f87944498` |
| `164812742535` | `164812742535.log` | 171,933 | `7c1bb71cd21c3eb00cc82119351d4ebbeaa112ab6d5e4e09f8eb36277fc08420` |
| `164812742272` | `164812742272.log` | 171,933 | `20c254c58a0597efff7e92d46541d27a3b88769243ce5d219e8423ccbb1af9d8` |

Independent retrieval: `GET https://api.github.com/repos/alspaca1816/Fragua/actions/jobs/{job_id}/logs` (read-only; requires repository read access). No log is missing; all ten verified.

## 10. Status statements (required)

* **Final-head verification FAILED.** Run `53221420749` at `3650b7a` is not a successful compatibility verification of any Tier-1 cell.
* **J-3 Step 5 remains PENDING** — independent Tier-1 inspection must be re-performed against a future green remediation-head run; this record does not pass Step 5.
* **CP-06 remains `PARTIALLY COMPLETE`.**
* **Windows `CI-WINDOWS-01` remains OPEN** as a separate Tier-2 disposition; the two documentation failures are tracked separately.
* **F-01 and F-02 formal closure and their accepted residuals (`F01-REV-01/02`, `F02-REM-REV-01`–`04`) remain unchanged.** In particular `F02-REM-REV-03` (final hosted POSIX rerun still required) remains open and is reinforced by this failed run.
* **Publication (`PUB-1` / `OD-04`) remains prohibited** without separate post-`CP-06` Owner authorization; this run performed no publication.
* **G4 governance changes remain outside PR #1** and untouched; nothing in this run tests or lands them.
* A new publication of the remediation head requires **separate Owner authorization** and is not authorized by this record.
