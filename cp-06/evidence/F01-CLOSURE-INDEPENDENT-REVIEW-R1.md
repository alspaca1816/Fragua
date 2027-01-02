# CLIForge — TC-009/R1/F-01 Formal Closure Record: Independent Review (R1)

* **Finding under review:** `TC-009/R1/F-01` formal closure record only — the new `2027-01-01` bullet appended at the end of Amendment History in `adr/ADR-0003-python-and-typer-compatibility-matrix.md` (line 44). No other finding is decided by this review.
* **Reviewer identity / model:** Muse Ember 1.1 Free (`opencode/muse-ember-1.1-free`), spawned as a fresh independent subagent reviewer.
* **Isolated-context confirmation:** Fresh, isolated context; no prior involvement in TC-009, D-A, G4-B, F-REV-02, or the closure drafting. Strictly read-only with respect to the repository, Git/PR/CI state, ADRs, and all prior external artifacts. Read-only checks only: file/git inspection, hash recomputation, and read-only `zipfile` inspection of the local stale wheel. No install, sync, build, test run, commit, push, or CI action was performed. The **only** file written is this report. The three pre-existing local G4 governance edits (`AGENTS.md`, `docs/ARCHITECTURE.md`, `src/cliforge/adapters/typer.py` docstring) were observed in `git status`/`git diff` and left untouched.
* **Repository state reviewed:** `C:\Users\LENOVO\Desktop\Test-Prototipes\CLIForge`, branch `validation/g4-b-hosted-posix-2026-12-31`, HEAD `fe608a6ae8c35e65d79c5a621255aef2392fc406`. Working tree: the closure bullet under review plus the three preserved G4 governance edits; untracked `.zcode/` and `dist/` pre-existing.
* **Owner authorization basis (supplied to this reviewer):** 2027-01-01, `America/Bogota`, exact time not supplied — D1 formally close F-01 using the verified D-A mitigation; D2 explicitly accept `F01-REV-01` and `F01-REV-02`; D6 keep CP-06 partially complete.

**Evidence classes:** `VERIFIED` = directly inspected from raw bytes in this review; `DERIVED` = sound deduction from verified premises (chain stated); `UNVERIFIED` = no sufficient evidence.

---

## 1. Exact reviewed hashes and sizes

SHA-256 of raw bytes (lower-case hex); sizes in bytes.

| # | Input | Bytes | SHA-256 |
|---|---|---:|---|
| 1 | `adr/ADR-0003-...md` at HEAD (`git show HEAD:...`, LF blob) | 3,900 | `cc494d827d69bb96652eaba4fc5e59c87b9e8e6f63fbfbee7e4962ccf0fcfa88` |
| 2 | `adr/ADR-0003-...md` working tree (CRLF checkout, closure bullet appended) | 5,971 | `05456d6b95c7d64fd3bfd7ba408f987000ddb78736912176d77943a29894f774` |
| 3 | `TC-009-R1-REVIEW-REPORT.md` (external original) | 32,019 | `6b878d7a416e9ce8cd3c7cb863300b62ced58f427b120a0b17a57add5e72ae44` |
| 4 | `cp-06/TC-009-OWNER-ACCEPTANCE.md` | 13,053 | `e596833ffdea2841cc1e259cd3e9769063db359ed6576d71857c682b65d64a41` |
| 5 | `pyproject.toml` | 722 | `6fb72d9c8f83d1bce8887b0f5b392e205850fcb5f7fb2cfb311ed160cd4c0ba2` |
| 6 | `uv.lock` | 308,170 | `d9b63ef66e085ff1729d035cec888332f5b5735d5bea837a23fca219affe50eb` |
| 7 | `.github/workflows/compatibility.yml` | 8,322 | `d91cd5ee70c2c44fb10e69695e203245e0cc4eacf45fabc4c98f7073eb2696d4` |
| 8 | `src/cliforge/adapters/typer.py` (working tree incl. G4 docstring edit) | 46,479 | `4d43ace478e2f8e8320f8da44ef93e18108df9b469f3578802ffcf6570806488` |
| 9 | Local stale wheel `dist/cliforge-0.1.0-py3-none-any.whl` (read-only inspection) | 39,191 | `c06683e7e45a5ea600297b6371c5d0b0afeb5c2596a84a7545af65da50c17fd7` |
| 10 | `F01-original-finding-recovery-r1.md` | 3,899 | `4ed508184b12b5ca3d442204324f3b99a33865468349df17cfd04d0f598fe493` |
| 11 | `F01-technical-reconciliation-r1.md` | 4,724 | `6dcca0e022b595cfe8c47748cc9e0d5b0333846a6deeeed402f0c226df3fee56` |
| 12 | `F01-INDEPENDENT-REVIEW-R1.md` | 17,618 | `f24ab9f09bf4e5574443902ddb2bfaf9479dddda2d9f4635ec53ffb8a6b55945` |
| 13 | `G4-B-DA-INDEPENDENT-REVIEW-R1.md` | 16,792 | `2de493cbf0ca4f72bc5c24281333adebe8e0fccbd205aa4ae8c5acc70685d0e3` |
| 14 | `F-REV-02-INDEPENDENT-REVIEW-R1.md` | 14,686 | `0c215b8f948bf20d2ecc250defd72dfc685883b76b5b5d066ab34384721e7f2a` |
| 15 | `F-REV-02-hosted-ci-matrix-report-r1.md` | 2,466 | `689c8f9dd87992bdfefc21acdf050e856fa5b026a3439847fc4fa4f7d23a0a98` |

ADR line-ending note: the HEAD blob is LF (42 LF, 0 CRLF); the working-tree file is CRLF (43 CRLF). Line-ending-normalized comparison (this review, executed) shows the working tree equals the HEAD lines verbatim plus exactly one appended line (line 44) — see check 6.

## 2. Methodology

1. Read the original F-01 definition in both primary sources (review §A line 22, §I lines 157–174, §K line 188; owner acceptance §4 lines 44–50, §5 line 98) before inspecting the closure bullet's claims.
2. Inspected the full `git diff -- adr/ADR-0003-...md`, `pyproject.toml:12`, `uv.lock` typer lines (342, 1420–1421), ADR-0003 Decision 2a and both Amendment History bullets, `_check_dependencies` (`typer.py:45–47,141–162`, incl. line 152), workflow `protocol_stderr` (lines 117–124) and clean-install step (lines 46–102), and the D-A / F-REV-02 / prior F-01 independent reviews.
3. Recomputed all hashes in §1 from raw bytes; performed the normalized HEAD-vs-working-tree ADR comparison; read-only-inspected the stale local wheel METADATA (`Requires-Dist: typer<1.0.0,>=0.29.2` — pre-D-A).
4. Verified each of the closure bullet's factual assertions against the hosted matrix report (run `53068257076`) and the workflow definition, treating prior reviewers' claims as leads and re-deriving from primary sources.

## 3. Mandated checks

### Check 1 — Original F-01 acceptance criteria correctly represented — **PASS**

Original contract (review §K line 188; owner record §4 lines 48–50; recovery §2–3): ordinary `pip install` resolved Typer `0.35.0` within `typer>=0.29.2,<1.0.0`; `CLIForge.__init__` emitted a 318-byte `UserWarning` to `stderr`, breaking strict `json.loads(stderr)` / `assert_clean_error_streams` on `CONFIRMATION_REQUIRED`/`COMMAND_ERROR` and violating the clean structured-`stderr` contract (`AC-ERR-01` / `CLI_PROTOCOL.md` §3); MAJOR; does not block TC-009 acceptance, **does block public distribution** until corrected; remedy disjunctive — warning isolation **or** narrowed bounds, **then re-validate the clean install**; formal closure by separate Owner decision under F-01's own ID.

The closure bullet (line 44) represents this accurately: "MAJOR, public-distribution blocker … under its own ID"; "clean structured `stderr` per `AC-ERR-01`/`CLI_PROTOCOL.md` §3"; "via warning isolation **or** narrowed `typer` bounds, then re-validate the clean install." The public-distribution blocking scope is stated; the bullet does not claim TC-009 acceptance was blocked (the acceptance record already closed TC-009 `ACCEPTED WITH FINDINGS`). No criterion is invented, dropped, or strengthened.

### Check 2 — D-A satisfies the applicable technical criteria — **PASS** (no-warning consequence **DERIVED**, as the bullet itself discloses)

* Metadata layer (**VERIFIED**): `pyproject.toml:12` is `"typer==0.29.3"` (722 B, `6fb72d9c…`).
* Lock layer (**VERIFIED**): `uv.lock:342` `specifier = "==0.29.3"`; typer package `version = "0.29.3"` at lines 1420–1421. D-A independent review verified zero churn (56 identical name/version pairs, 1 changed line) and `uv lock --check` exit 0; the lockfile hash here matches that review's manifest exactly.
* Ordinary-install mechanism eliminated (**DERIVED**, strong): a conforming resolver satisfying `==0.29.3` must install exactly 0.29.3 or fail; success therefore implies 0.29.3 installed, and the runtime gate (line 154) warns only when `found_typer != "0.29.3"`, so no warning path is taken. The former `0.35.0` selection path is closed at the declaration layer — precisely the original review's "narrowed bounds" branch, implemented as an exact pin (stronger than narrowing).
* Hosted revalidation (**VERIFIED** from the matrix report): run `53068257076` at head `fe608a6…` — 489 passed / 0 failed / 0 skipped on all seven POSIX cells (6 Tier-1 + Ubuntu 3.14 forward-compat), fresh builds with `uv sync --locked --dev` (installing `typer==0.29.3`), build/Twine success, and `CLEAN-INSTALL VERIFICATION PASSED` in all Tier-1 jobs. The bullet's "489 passed / 0 failed / 0 skipped on all seven POSIX environments" is exact.

### Check 3 — Both residuals explicitly disclosed and accurately characterized — **PASS** (one precision note, finding `F01C-REV-01`)

* `F01-REV-01` (bullet): "the intentionally broad runtime gate still warns-and-probes if a non-`0.29.3` Typer is force-present in an unsupported host — retained by design, distinct from ordinary conforming installation behavior, where the exact pin selects `0.29.3` and no warning path is taken." **VERIFIED in substance:** `_TYPER_MIN=(0,29,2)` / `_TYPER_MAX=(1,0,0)` (lines 46–47); any in-gate version `!= 0.29.3` warns then `_probe_surface()` (lines 154–162); error text at line 152 reads `typer==0.29.3` (F-REV-02 `F-REV02-REV-01` residual, independently reviewed). The unsupported-host vs ordinary-install distinction is the correct reading of the original finding, whose mechanism was ordinary resolution, not force-presence. Precision note: warn-and-probe applies only to in-gate versions; out-of-gate force-present versions raise `CLIForgeConfigurationError` (lines 149–153) — see register.
* `F01-REV-02` (bullet): "hosted clean-install checks strip a `UserWarning: CLIForge: Typer ` prefix defensively and do not directly assert the clean-venv Typer version, so version identity there is DERIVED from the exact pin plus successful resolution rather than directly logged." **VERIFIED:** `protocol_stderr` (lines 117–124) still tolerates/strips that warning prefix before JSON validation; the clean-install step (lines 67–102) asserts cliforge origin/version only — no clean-venv Typer version or fresh-wheel METADATA assertion exists. The bullet's `DERIVED` label matches the prior F-01 review's C1/C8 classification exactly, and its "accepted as sufficient … on the corroborated pin/lock/hosted evidence" faithfully records the owner's D2 acceptance.

### Check 4 — Owner acceptance traceable, no fabricated timestamp — **PASS**

The bullet header reads `2027-01-01 — TC-009/R1/F-01 Formal Closure ([OWNER-APPROVED], America/Bogota; exact approval time not supplied)`. This matches the authorization supplied to this reviewer: D1 (formal closure under F-01's own ID using the D-A mitigation — embodied in "Formally closes … **FORMALLY CLOSED** as of this entry") and D2 (explicit acceptance of `F01-REV-01`/`F01-REV-02` — embodied verbatim in "Owner explicitly accepts residual …"). No time, signature, or execution result is fabricated. (The D1/D2 codes themselves are not printed in the bullet; their substance, date, timezone, and no-time-supplied qualifier are complete and traceable.)

### Check 5 — No unrelated findings closed — **PASS**

The bullet's disposition states: "`TC-009/R1/F-02` remains open, and `F-REV-01`, `F-REV-03`–`F-REV-05`, `CI-WINDOWS-01`, `TC-009/R1/F-03`–`F-05`/`I-03` are preserved unchanged; CP-06 remains partially complete." This matches the authorization (D6) and the prior registers: F-02 (sdist hygiene) untouched and still a public-distribution blocker in its own right; the D-A informational findings, `CI-WINDOWS-01`, and F-03/F-04/F-05/I-03 all preserved. The bullet claims closure for `TC-009/R1/F-01` only and expressly decides no other finding. CP-06 correctly remains partially complete — this closure does not establish public-distribution readiness (F-02 open; OD-04 unchanged).

### Check 6 — Append-only record preserves historical decisions — **PASS**

`git diff -- adr/ADR-0003-...md` shows exactly one appended bullet (line 44) at the end of Amendment History; the only "deleted" line is the 2026-12-31 bullet re-emitted with its terminating newline (its text is byte-identical). Executed normalized comparison: working-tree lines = HEAD lines verbatim + the one new line. Decisions 1 (line 13), 2 historical (line 14), 2a (line 15), 3 (line 16), the `Accepted` 2026-12-08 status/date, and the 2026-12-31 D-A amendment (line 43, including "`TC-009/R1/F-01` remains a separate finding and is not automatically resolved by this pin") are all unchanged. The file still has no trailing newline at EOF, consistent with appending one final bullet.

## 4. Findings register

| ID | Severity | Location | Evidence | Required correction | Disposition |
|---|---|---|---|---|---|
| `F01C-REV-01` | MINOR (precision; non-blocking) | Closure bullet line 44 (`F01-REV-01` clause) vs `src/cliforge/adapters/typer.py:149–162` | The bullet says the gate "warns-and-probes if a non-`0.29.3` Typer is force-present." In fact warn+probe applies only to in-gate versions (`0.29.2 ≤ v < 1.0.0`, `!= 0.29.3`); out-of-gate force-present versions raise `CLIForgeConfigurationError` at lines 149–153 with the `typer==0.29.3` text (line 152) and never warn. | None required for closure support. Optionally, a future append-only clarifying note could add the in-gate qualifier. The shorthand overstates (does not conceal) the residual and does not affect the unsupported-host disposition the owner accepted. | **Accepted; non-blocking.** No correction required before relying on this closure. |
| `F01C-REV-02` | INFORMATIONAL (hygiene; non-blocking) | Closure bullet line 44 (omission) vs prior F-01 review §7 condition 3 / `F01-REV-03` | Prior review condition 3 asked the closure entry to also record stale-wheel disposal. The bullet does not mention `F01-REV-03`. This review verified read-only that the untracked local wheel (`c06683e7…`, 39,191 B) still declares the pre-D-A `Requires-Dist: typer<1.0.0,>=0.29.2`; hosted evidence used fresh ephemeral builds and OD-04 prohibits publication, so the stale artifact contaminates nothing. | Discard/rebuild the stale local wheel before any distribution; never distribute or rely on it. Catchable in routine hygiene; no republication of the closure record required. | **Accepted; non-blocking.** Does not undermine the hosted/pin/lock evidence or the closure. |
| `F01C-REV-03` | INFORMATIONAL (precision; non-blocking) | Closure bullet line 44 ("fresh-build isolated-wheel verification passed") vs `.github/workflows/compatibility.yml:46–143,180–213` | The isolated-wheel step exists only in the Tier-1 job (lines 46–143); the Ubuntu 3.14 forward-compat job (lines 189–213) runs build/Twine but no isolated-wheel step. The bullet's 489/0/0-on-seven-POSIX claim is exact, and its isolated-wheel clause is true for the six Tier-1 cells (matrix report: "in all Tier-1 jobs"); read as applying to all seven, it would overstate. 3.14 is non-blocking forward-compat, outside the Tier-1 revalidation the original finding required. | None required. Future wording could scope the isolated-wheel clause to Tier-1 explicitly. | **Accepted; non-blocking.** Tier-1 revalidation (the required scope) is fully evidenced. |

**BLOCKER findings:** none. **MAJOR findings:** none. **MINOR:** `F01C-REV-01`. **INFORMATIONAL:** `F01C-REV-02`, `F01C-REV-03`. No finding blocks closure support.

## 5. Verdict and F-01 closure-support determination

**Verdict: APPROVED WITH FINDINGS** (no blocking findings).

**F-01 closure support: SUPPORTED.** All six mandated checks pass: the original acceptance contract (warning isolation **or** narrowed bounds, then clean-install revalidation; `AC-ERR-01` impact; public-distribution blocking scope) is faithfully represented; D-A's exact pin is verified at the metadata and lock layers with the ordinary-install `0.35.0` mechanism eliminated and hosted revalidation corroborated (run `53068257076`, 489/0/0 on all seven POSIX cells); both residuals `F01-REV-01` and `F01-REV-02` are explicitly disclosed with accurate substance and the `DERIVED` evidence label preserved; owner acceptance is traceable to 2027-01-01 `America/Bogota` (D1/D2 in substance, exact time not supplied, nothing fabricated); no unrelated finding is closed (F-02 open; F-REV-01/03–05, CI-WINDOWS-01, F-03–F-05/I-03 preserved; CP-06 partially complete); and the append-only diff preserves Decisions 1, 2 (historical), 2a, 3 and the 2026-12-31 amendment verbatim. The three register findings are precision/hygiene notes that do not affect the technical resolution or the owner's accepted residuals.

This determination supports reliance on the closure record. It does not itself close F-01, CP-06, or any other finding, and it authorizes no publication (OD-04 unchanged).

*End of independent review. No repository, Git, environment, artifact, or prior external file mutation was performed; the only file written is this report.*
