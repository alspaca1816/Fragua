# CP-06 Evidence and Owner Decisions Record (R1)

* **Record:** `cp-06/CP-06-EVIDENCE-AND-OWNER-DECISIONS.md` (new CP-06 evidence/decision record; no prior canonical record of this name existed)
* **Date:** 2027-01-01 · **Timezone:** `America/Bogota` · **Exact approval time:** not supplied where not previously supplied (no timestamps fabricated)
* **Baseline:** branch `validation/g4-b-hosted-posix-2026-12-31`, HEAD `809584aa888d600c5906ce20c30c8f84f66fb222`; published remote branch `fe608a6ae8c35e65d79c5a621255aef2392fc406`; `main` `a9e57ab29a03b7fabce591d2073628c4d49c5e71`.
* **Evidence classification:** `VERIFIED` (direct repository/Git/GitHub/artifact evidence in this task), `DERIVED` (logical consequence of VERIFIED), `REPORTED` (execution/Owner report not independently reproduced here), `UNVERIFIED` (not established), `DISPUTED` (conflicting evidence). Source priority: repository objects > preserved hashes > GitHub logs > independent reviews > Owner decisions > Builder reports > historical plans.

## 1. Formal finding dispositions (cross-reference)

| ID | Formal status | Evidence / commit | Accepted residuals |
|---|---|---|---|
| `TC-009/R1/F-01` | **FORMALLY CLOSED** | ADR-0003 append-only 2027-01-01 entry, commit `4209eba7174e47f023dd4c2b478cccfcb972ad66` (ADR-0003 only); independent closure review `B` **APPROVED WITH FINDINGS** (closure SUPPORTED); D1/D2 APPROVED 2027-01-01 | `F01-REV-01` (broad runtime gate retained by design; unsupported-host warn-and-probe only), `F01-REV-02` (DERIVED clean-venv identity) |
| `TC-009/R1/F-02` | **FORMALLY CLOSED** | K1 ratification `K1-F02-CLOSURE-RATIFICATION-R1.md` (`f60df7a7…`, 2027-01-01 `America/Bogota`, exact time not supplied); implementation commit `809584aa888d600c5906ce20c30c8f84f66fb222` (`pyproject.toml` only, `[tool.hatch.build.targets.sdist] only-include = ["src/cliforge"]`); independent review `J` **APPROVED WITH FINDINGS** (technical remediation VALIDATED); A–O evidence set | `F02-REM-REV-01` (working-tree artifact provenance), `F02-REM-REV-02` (unpinned Hatchling build dependency), `F02-REM-REV-03` (final hosted POSIX rerun at updated head still required), `F02-REM-REV-04` (MINOR log hygiene) |

The four F-02 residuals and the two F-01 residuals remain explicit, separate, and non-blocking; they are **not** relabelled resolved. Other independent findings (`F-REV-01`, `F-REV-03`–`05`, `F-REV02-REV-01`–`04`, `CI-WINDOWS-01`, `TC-009/R1/F-03`–`F-05`/`I-03`, `R1-03`–`R1-06`, `C-01`) remain separate and unchanged.

## 2. Durable evidence archive (`cp-06/evidence/`)

Byte-identical copies of A–O plus K1 were placed under `cp-06/evidence/`; each source/destination pair verified byte-for-byte with full SHA-256 in `cp-06/evidence/CP-06-EVIDENCE-MANIFEST.md`. Secret/credential pattern scan of all 16 artifacts: **0 credential/secret hits** (VERIFIED); provenance-only Windows host-path references remain in 6 copied reports (8 occurrences, `R1-IND-01` — no credentials/tokens, byte-identical to originals). All 16 are suitable for permanent repository inclusion; external path references are documented as provenance only.

**External-only supporting artifacts (not copied):** `ci-logs2/` hosted job log archives and `ci-logs2-summary.txt` (10 jobs, VERIFIED via external read), `f02-fresh-dist/` fresh artifacts (`eaca340a…` sdist, `a5167572…` wheel — uploaded never; quarantine historical `dist/` in repo), `f02-venv-wheel`/`f02-venv-sdist` isolated venvs, `f02_smoke.py`/`f02_audit.py`, and `f02-*.log` execution logs. Their hashes and results are recorded in the durable A–O reports (E/F/G/H/I); retention is **external**, not repository-durable, by design (no binaries/venvs/logs copied into the repo).

## 3. CP-06 criterion reconciliation

| Criterion | Status | Evidence | Class | Residual / limitation | Next required action |
|---|---|---|---|---|---|
| `AC-DIST-01` local wheel+sdist build, no upload | **PASS** | E `7a2b5f73…`, H/I; 34,013 B sdist + 39,683 B wheel, no index upload | VERIFIED | Built from working tree (`F02-REM-REV-01`) | Rebuild at final committed head |
| `AC-DIST-02` `twine check` both | **PASS** | G `0e4a5b81…`: exit 0, both PASSED | VERIFIED | Log brevity `F02-REM-REV-04` | Repeat at final head |
| `AC-DIST-03` example/README + isolated install | **PASS** | H `150b744d…`, I `adfce08c…`: 20/20 strict smoke in 2 independent venvs | VERIFIED | Tier-2 Python 3.14.5 local only (`F02-REM-REV-03`) | Hosted final-head rerun |
| `AC-DIST-04` wheel `py.typed`, no tests/examples | **PASS** | F `96a7b941…`: 15-member wheel | VERIFIED | — | Confirm at final head |
| F-02 sdist membership/exclusion + secret scan | **PASS** | C/F/J: 15-member sdist, `tests/`/`docs/`/`examples/` + all problematic paths absent, 0 secret hits | VERIFIED | Hosted workflow lacks sdist audit | Keep local evidence; optional separate CI hardening |
| `AC-PKG-02` clean-env import | **PASS** | H/I: bare `import cliforge`, `typer`/`click` absent from `sys.modules` | VERIFIED | — | Hosted final-head rerun |
| `AC-PKG-04` Phase 2 gates | **PASS** (published head; local focused post-change) | Hosted run `53068257076` 489/0/0 ×7 POSIX; local focused 14 passed (`f02-focused-tests.log`) | VERIFIED | Full Phase-2 at `809584a` not yet hosted | Hosted final-head rerun |
| `CMP-001`/`OD-01` Tier-1 matrix (6 cells) | **PASS** at `fe608a6…` | `53068257076`, `ci-logs2-summary.txt`: Ubuntu/macOS × 3.11–3.13 `489 passed` each, 0 failed, 0 skipped; 3.14 `489 passed` non-blocking | VERIFIED | Applies to `fe608a6…`, NOT `809584a…` | Final-head rerun + inspection |
| `CI-WINDOWS-01` Tier-2 best-effort | **OPEN — non-blocking** | `ci-logs2-summary.txt`: 3 Windows jobs, `24 failed, 465 passed` each (23 CRLF golden-fixture + 1 `test_child_real_pipe_closed_by_consumer` `assert 120 == 1`) | VERIFIED | Preserved `CI-WINDOWS-01` | Separate finding; do not promote to Tier-1 |
| `TC-009/R1/F-01` | **FORMALLY CLOSED** | ADR-0003 + `4209eba…`; B | VERIFIED | `F01-REV-01/02` | None for finding |
| `TC-009/R1/F-02` | **FORMALLY CLOSED** | K1 + `809584a…`; C–J | VERIFIED | `F02-REM-REV-01`–`04` | Final-head hosted validation (`F02-REM-REV-03`) |
| `J-3` (exact definition recovered from `cp-06/CP-06-OWNER-DECISIONS.md` §5) | **PENDING — separate Owner authorization required** | `cp-06/CP-06-OWNER-DECISIONS.md` §5: six-step Git/CI sequencing — implementation+local validation → independent review → **separate Owner decision authorizing commit & push** → live CI → independent Tier-1 inspection → CP-06 closure review; J-3 itself grants no Git operations | VERIFIED | Local commits `4209eba`/`809584a` exist, but neither pushed nor final-head CI run | Separate Owner commit/push authorization; final-head CI; independent inspection |
| Publication / `OD-04` | **PROHIBITED** | `AGENTS.md` OD-04; D7 deferral | VERIFIED | No PyPI/reservation/release/tag performed | Separate post-CP-06 Owner authorization |
| **CP-06 conclusion** | **`CP-06 — PARTIALLY COMPLETE`** | All functional/closure evidence above; pending final-head publication/CI/J-3 | DERIVED | Formal CP-06 closure not authorized | J-3 sequence completion + separate closure ratification |

## 4. Pending items (explicit)

Updated local documentation publication; G4 governance change landing (3 local edits); final PR-head publication (2 local commits ahead of remote); hosted CI rerun on the final PR head; final-head evidence verification; CP-06 gate re-confirmation; J-3 ratification; formal CP-06 closure. **None performed in this task.**

## 5. Addendum — J-3 Steps 3 and 4 (2027-01-02 UTC; append-only; supersedes no R1 row above)

This addendum records later execution against the R1 baseline above (`809584a`, 2 local commits ahead). R1 rows in §1–§4 are preserved as the historical `809584a`-time snapshot and are not retrospectively altered.

* **J-3 Step 3 — executed (2027-01-02 00:14:01–00:14:05 UTC).** Under explicit Owner authorization, the four local-only commits `4209eba` (F-01 ADR closure), `809584a` (F-02 sdist policy), `a1a5655` (DOC-1A), and `3650b7a` (DOC-1B) were published in a single fast-forward push (`fe608a6..3650b7a`) to `origin/validation/g4-b-hosted-posix-2026-12-31`. PR #1 was updated to head `3650b7a0e241877dd5ba693dc2106742cb3e33d9` (6 commits). G4 tracked edits, `.zcode`, and `dist/` artifacts were excluded and remain local.
* **J-3 Step 4 — executed and FAILED.** Automatic Compatibility run `53221420749` (event `pull_request`, attempt 1) ran at head `3650b7a` from `2027-01-02T00:14:09Z` to `00:15:00Z` (Bogotá 2027-01-01 19:14–19:15) with **`conclusion=failure`**. All six Tier-1 POSIX cells encountered the **same two documentation/test-contract failures** (`2 failed, 487 passed` each); Ubuntu `3.14` likewise. The three Windows Tier-2 jobs (`26 failed, 463 passed` each) additionally retained their **24 existing `CI-WINDOWS-01` failures**, which remain a separate finding. Lint, format, and strict mypy passed in every job; **build, `twine check`, and hosted isolated-wheel verification were skipped** at this head. Durable evidence: `cp-06/evidence/J3-STEP4-FINAL-HEAD-CI-EVIDENCE-R1.md` (manifest ID `P`).
* **Independent review confirmed the diagnosis** (`J3-STEP5-INDEPENDENT-REVIEW-R1.md`, external): documentation/test-contract drift introduced by DOC-1A (`a1a5655`) not mirrored in `tests/test_compatibility_matrix.py`; **not** a G4 runtime regression. J-3 Step 5 did **not** pass.
* **Option A was subsequently Owner-approved for bounded remediation R1** (evidence-aware compatibility tests, README/COMPATIBILITY/TESTING/TC-009 reconciliation, this addendum, manifest row, Step-4 evidence record) over an exact eight-file allowlist. Implementation and local validation are prepared; **local commit and push require separate Owner authorizations**.
* **Step 5 remains PENDING** — independent Tier-1 inspection must target a future green remediation-head run; run `53068257076` at `fe608a6` remains the historical success and is attributed only to that head.
* A new remediation-head publication requires **separate Owner authorization**.
* **CP-06 remains `PARTIALLY COMPLETE`.**
* **`CI-WINDOWS-01` remains OPEN** (separate Tier-2 disposition; not folded with the two documentation failures).
* **F-01/F-02 formal closure and accepted residuals (`F01-REV-01/02`, `F02-REM-REV-01`–`04`) remain unchanged**; `F02-REM-REV-03` (final hosted POSIX rerun still required) is reinforced by the failed run.
* **`PUB-1` / `OD-04` remains prohibited** without separate post-`CP-06` authorization.
* **G4 remains outside PR #1.**
