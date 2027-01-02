# CLIForge Compatibility Specification (`v0.1` — Reconciled)

## 1. Evidence & Governance Notice (`F-06`)
This document separates **declared compatibility constraints**, the **intended CI test-target matrix**, **actually executed verification**, and **untested forward-compatibility targets**.
* **Historical Baseline (`cbb1caead62b707f47395f2d9fbf0d0ce9b50be3`) `[HISTORICAL]`:** The original `CP-02` audit snapshot is not current repository HEAD. At that baseline, no `.github/workflows/` run or local Python runtime check (`ENV-01`) had executed; those original `CP-02` limitations remain historically accurate.
* **Subsequent local evidence (`CP-03`, `CP-04`, `CP-05`):** Local Python `3.14.5` / Windows builder and reviewer execution established package foundation, protocol integration, and MVP acceptance (`cp-03/`, `cp-04/`, `cp-05/CP-05-CLOSURE-RECORD.md`). These runs are Tier-2 local evidence, not Tier-1 CI.
* **Hosted evidence at published head `fe608a6ae8c35e65d79c5a621255aef2392fc406` `[VERIFIED]`:** GitHub Actions Compatibility run `53068257076` completed with `success`; all six Tier-1 POSIX cells and Ubuntu Python `3.14` passed `489` tests each with zero failures and zero skips (verified in job logs `ci-logs2-summary.txt`). Windows Tier-2 jobs failed on the preserved `CI-WINDOWS-01` family (24 failed / 465 passed per job).
* **Pending final-head validation → executed and FAILED (state before remediation R1):** The four local commits `4209eba` (F-01 ADR closure), `809584a` (F-02 sdist policy), `a1a5655` (DOC-1A), and `3650b7a` (DOC-1B) were published under explicit Owner authorization (J-3 Step 3). Automatic Compatibility run `53221420749` at head `3650b7a0e241877dd5ba693dc2106742cb3e33d9` executed on 2027-01-02 (00:14:09–00:15:00 UTC) and **FAILED**: two deterministic documentation/test-contract failures in `tests/test_compatibility_matrix.py` (`test_documented_tier1_policy_agrees_with_ci_matrix`, `test_policy_documents_tier2_forward_compat_and_unverified_status`) in all six POSIX Tier-1 cells (`2 failed, 487 passed` each); build, `twine check`, and isolated-wheel verification were skipped. **This run is not a successful final-head compatibility verification** and did not test the G4 runtime (ruff/format/mypy passed; the 487 passing tests include the runtime suites). Root cause was the DOC-1A table-model change not being mirrored in its guarding tests — fixed by this remediation, not by any source change. A hosted rerun at the remediation head remains `[PENDING]` at the time of this documentation snapshot. CP-06 remains `PARTIALLY COMPLETE`.
* **Owner-Confirmed Platform Policy (`OD-01` Option A `[OWNER-RATIFIED]`):** The project owner ratified Option A on 2026-12-11. Linux (`ubuntu-latest`) and macOS (`macos-latest`) on Python `3.11`–`3.13` are binding Tier-1 blocking CI targets for `v0.1`; Windows is Tier-2 best-effort compatibility in `v0.1`. This ratification settles policy only and does not constitute runtime or CI verification.

---

## 2. Declared Package Compatibility Requirements (`[APPROVED]` / `ADR-0003` Accepted)
* **Python Runtime (`pyproject.toml`):** `requires-python = ">=3.11"` (`[APPROVED]`). Python `<3.11` (`3.8`, `3.9`, `3.10`) is explicitly unsupported.
* **Core Runtime Dependencies (`[APPROVED]` / `OD-03` Option A `[OWNER-RATIFIED]`):**
  * `pydantic >= 2.5.3, < 3.0.0`
  * `typer==0.29.3` (exact pin per ADR-0003 Decision 2a; `F-REV-02` active references aligned)
  * Zero standalone `click` dependency (`OD-03` Option A `[OWNER-RATIFIED]`: supported public Typer APIs + structural `typing.Protocol` duck-typing; no private `typer._click` imports).
* **Text & Stream Encoding Contract (`[APPROVED]`):** All JSON protocol outputs use explicit UTF-8 encoding and LF (`\n`) line endings independent of host `os.linesep` or OS locale defaults.

---

## 3. Intended CI Test-Target Matrix & Hosted Results (`OD-01` Option A `[OWNER-RATIFIED]`; `.github/workflows/compatibility.yml` implemented)

Published Compatibility run `53068257076` at head `fe608a6ae8c35e65d79c5a621255aef2392fc406` `[VERIFIED]` from `ci-logs2-summary.txt`:

| Target Category | Platform / Interpreter | Policy Classification | Published-Head Result (`53068257076`) |
|---|---|---|---|
| **Baseline Linux** | `ubuntu-latest` × Python `3.11`, `3.12`, `3.13` | Tier-1 Blocking (`OD-01` Option A) | **PASS** — `489 passed` each (0 failed, 0 skipped); build, `twine check`, isolated wheel verification passed |
| **Baseline macOS** | `macos-latest` × Python `3.11`, `3.12`, `3.13` | Tier-1 Blocking (`OD-01` Option A) | **PASS** — `489 passed` each (0 failed, 0 skipped); build, `twine check`, isolated wheel verification passed |
| **Forward compatibility** | `ubuntu-latest` × Python `3.14` | Non-blocking forward compatibility (`continue-on-error: true`) | **PASS** — `489 passed` (0 failed, 0 skipped); not part of the blocking Tier-1 matrix |
| **Windows Compatibility** | `windows-latest` × Python `3.11`, `3.12`, `3.13` | Tier-2 Best-Effort (`OD-01` Option A; not a blocking Tier-1 cell) | **FAIL** — `24 failed, 465 passed` per job; preserved `CI-WINDOWS-01` family (23 LF/CRLF golden-fixture mismatches + 1 closed-pipe `assert 120 == 1` in `test_child_real_pipe_closed_by_consumer`) |
| **Python 3.15** | Any | Forward-compatible target (`ADR-0003`) | **Not tested** |
| **Legacy Python** | Python `< 3.11` (`3.8`–`3.10`) | Explicitly Excluded | **Excluded by Design** (`requires-python = ">=3.11"`) |

The matrix is **not** entirely green: Windows Tier-2 failures remain visible and are classified as `CI-WINDOWS-01`, non-blocking under `OD-01`. The results above apply only to published head `fe608a6`. **Run `53221420749` at head `3650b7a0e241877dd5ba693dc2106742cb3e33d9` FAILED** (2027-01-02 UTC): two deterministic documentation/test-contract failures in all six POSIX Tier-1 cells, no successful final-head verification — the state before this remediation. A remediation-head hosted rerun remains `[PENDING]`.

---

## 4. Compatibility Verification Lifecycle
1. **`CP-03` (`TC-001`):** Local builder records live `python --version` (`>=3.11`), `uv --version`, and resolved `typer`/`pydantic` versions (`ENV-01`).
2. **`CP-06` (`TC-009`):** Authored `.github/workflows/compatibility.yml` and `tests/test_compatibility_matrix.py` implementing the ratified `OD-01` Option A policy, plus `examples/task_runner_cli.py` and final `README.md`.
3. **Published-head CI evidence (`53068257076` at `fe608a6`):** All six Tier-1 POSIX cells + Ubuntu `3.14` green (`489 passed / 0 failed / 0 skipped` each), with locked sync, Ruff/format/mypy, build, `twine check`, and **isolated wheel installation** (`CLEAN-INSTALL VERIFICATION PASSED` on Tier-1 jobs). Three Windows Tier-2 jobs failed with `CI-WINDOWS-01`.
4. **Local post-F-02 validation (not hosted CI):** Fresh sdist/wheel build, 15-member sdist audit, secret scan (0 hits), `twine check` PASSED both, and two independent isolated venvs installing from **wheel** and from **sdist** (PEP 517 build isolation) with 20/20 strict smoke checks each (`cp-06/evidence/` E–I). **The current hosted workflow performs isolated wheel installation only, not a complete isolated sdist installation.**
5. **Final-head hosted run — executed and FAILED (before remediation R1):** After the four local commits were published, Compatibility run `53221420749` executed at head `3650b7a0e241877dd5ba693dc2106742cb3e33d9` (2027-01-02 00:14–00:15 UTC) and completed with `conclusion=failure` — the same two documentation/test-contract failures in every Tier-1 cell (`2 failed, 487 passed` each), with build, `twine check`, and isolated-wheel verification skipped. Evidence: `cp-06/evidence/J3-STEP4-FINAL-HEAD-CI-EVIDENCE-R1.md`. This is not a final-head verification.
6. **Pending remediation-head hosted rerun:** A hosted Compatibility rerun at the remediation head (published under a separate Owner authorization) remains `[PENDING]`, together with independent J-3 Step-5 Tier-1 inspection and CP-06 gate re-confirmation.

## 5. Source Distribution Inclusion Policy (`TC-009/R1/F-02`, committed in `809584a`)
```toml
[tool.hatch.build.targets.sdist]
only-include = ["src/cliforge"]
```
Under the tested configuration (Hatchling `1.33.0`), the backend generated `PKG-INFO` and force-included `README.md` and `pyproject.toml`, producing a **15-member sdist**: 12 `src/cliforge/**` package files (incl. `py.typed`) + `README.md`, `pyproject.toml`, and `PKG-INFO`. Intended exclusions: `tests/`, `docs/`, `examples/`, plus caches, agent plans, internal governance records, CI configuration, and dev lockfile. Hatchling is **not** pinned in `[build-system]`; reproducibility of arbitrary future builds is not claimed — the audited member list is the proof for the validated artifacts.
