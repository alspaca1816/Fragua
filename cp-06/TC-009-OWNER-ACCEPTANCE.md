# TC-009 Owner Acceptance Record — CP-06

* **Record:** `cp-06/TC-009-OWNER-ACCEPTANCE.md` (canonical, append-only governance history)
* **Checkpoint:** `CP-06` — Distribution Readiness
* **Task:** `TC-009` — Reference Typer Integration Example and Clean-Environment Release Verification
* **Acceptance decision:** `TC-009 ACCEPTED WITH FINDINGS — OWNER-RATIFIED`
* **Decision date:** 2026-12-30 (`America/Bogota`)
* **Repository:** `alspaca1816/Fragua`; local root `C:\Users\LENOVO\Desktop\Test-Prototipes\CLIForge`; branch `main`
* **Record type:** Owner-acceptance ratification record (documentation only; authorizes no execution)
* **No signature, exact time of decision, commit hash, or execution result is claimed beyond what is stated below.**

---

## 1. Owner acceptance decision

The Project Owner explicitly decided:

> **`TC-009 ACCEPTED WITH FINDINGS — OWNER-RATIFIED`**

Decision date: **2026-12-30**, timezone **America/Bogota**.

This record is the repository-side transcription of that ruling. It accepts the TC-009 implementation as independently reviewed. It does **not** establish public-distribution readiness, does **not** authorize remediation, commit, push, live CI execution, publication, or CP-06 closure, and leaves every independently established finding exactly as classified. `OD-04`'s restriction on external package publication remains unchanged.

## 2. Independent review basis

* **Independent Technical Review R1:** `TC-009-R1-REVIEW-REPORT.md`
* **Path:** `C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-tc009-r1-review\TC-009-R1-REVIEW-REPORT.md` (external, not committed to the repository)
* **Size:** 32,019 bytes
* **SHA-256:** `6b878d7a416e9ce8cd3c7cb863300b62ced58f427b120a0b17a57add5e72ae44`
* **Exact verdict:** **`APPROVED WITH FINDINGS`** — for TC-009 implementation acceptance
* **Aggregate severity totals:** **0 BLOCKER, 2 MAJOR, 1 MINOR, 3 INFORMATIONAL** (six findings total)
* **Supporting Builder evidence (not a substitute for independent findings):** `C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-tc009-implementation\TC-009-IMPLEMENTATION-REPORT.md` — 34,392 bytes, SHA-256 `e3ffabb7836754d4eddce9feb4ef4c5a040e8d2e12c73ff3a9a59bb2461035ba`.

The independent review is the authoritative source for the six findings below. The Builder report is supporting implementation evidence only.

## 3. Builder-reported versus independently established findings

* **Builder-reported findings** appear in the Builder implementation report §K as `F-01`–`F-05`, with the Builder's own severities: Typer warning observation (MINOR), sdist content hygiene (MINOR), Windows/Python 3.14.5 evidence limitation (INFORMATIONAL), static workflow validation limitation (INFORMATIONAL), and workflow action version currency (INFORMATIONAL).
* **Independently established findings** appear in the independent review §A/§H/§I/§K as `TC-009/R1/F-01`, `TC-009/R1/F-02`, `TC-009/R1/F-03`, `TC-009/R1/F-04`, `TC-009/R1/F-05`, and `TC-009/R1/I-03`.
* The independent review **upgraded** the Builder's two MINOR findings (Typer warning; sdist hygiene) to **MAJOR** and retained them as public-distribution blockers. That upgrade, and every independent classification below, is preserved exactly. No finding is resolved, downgraded, reclassified, or silently dropped by this acceptance.

## 4. Findings register — preserved exactly as independently classified

### `TC-009/R1/F-01` — MAJOR (Builder: MINOR) — Product / protocol / packaging compatibility

* **Affected path / member:** `src/cliforge/adapters/typer.py:45,141–176,984`; `pyproject.toml:12`; `clean_install_evidence.json`.
* **Evidence (independent review):** Normal `pip install` of the built wheel resolves Typer `0.35.0` within the declared `typer>=0.29.2,<1.0.0` bounds. `CLIForge.__init__` emits a 318-byte `UserWarning` to `stderr` on every process, preceding structured error envelopes. Strict `json.loads(stderr)` and `cliforge.testing.assert_clean_error_streams` fail on `CONFIRMATION_REQUIRED` and `COMMAND_ERROR` scenarios. The CI workflow and clean-install checks explicitly strip the warning rather than resolving it (`compatibility.yml:117–124`). Core JSON payloads and exit codes remain correct; the locked CI dependency version (Typer `0.29.3` via `uv sync --locked --dev`) did not reproduce the issue.
* **Acceptance criterion impact:** violates the clean structured `stderr` contract for `AC-ERR-01` / `CLI_PROTOCOL.md` §3 in an ordinary supported installation.
* **Reviewer disposition:** does **not** block TC-009 acceptance (locked local/CI implementation acceptance); **does block public distribution** until warning routing or dependency bounds are corrected. Scope: outside the five-path TC-009 scope. Recommended Owner decision recorded by the reviewer: separate decision authorizing targeted `typer.py` warning isolation or a narrowed `typer` upper bound, then re-validating the clean install.
* **Acceptance-record status:** `RETAINED — UNRESOLVED MAJOR PUBLIC-DISTRIBUTION BLOCKER`.

### `TC-009/R1/F-02` — MAJOR (Builder: MINOR) — Packaging / release hygiene (no credentials found)

* **Affected path / member:** `dist/cliforge-0.1.0.tar.gz` (93 members; `.hypothesis/` 15 files, `.zcode/…md`, `cp-02/`–`cp-06/`, `task-cards/`, `AGENTS.md`, `backlog.md`, `adr/`, `tests/`, `examples/`).
* **Evidence (independent review):** Full `tarfile` member inventory plus keyword scan of all text members. The sdist contains inappropriate repository material including `.hypothesis/`, `.zcode/`, CP governance records, tests, and examples. 127 keyword hits are documentation/redaction patterns/synthetic fixtures only; **no private credentials, API keys, tokens, passwords, private keys, or sensitive environment data were found**. The `.zcode/` plan contains a host-local absolute path. No `.coverage` entry is present in the final sdist.
* **Acceptance criterion impact:** `AC-DIST-01/02/04` and `PKG-001` are satisfied; no acceptance criterion requires a narrower sdist selection.
* **Reviewer disposition:** does **not** block TC-009 acceptance; **does block public distribution** — the sdist is not acceptable for eventual public distribution until sdist selection is narrowed in `pyproject.toml`. Scope: outside the five-path TC-009 scope. Recommended Owner decision recorded by the reviewer: separate decision authorizing `[tool.hatch.build.targets.sdist]` inclusion rules before any public sdist upload.
* **Acceptance-record status:** `RETAINED — UNRESOLVED MAJOR PUBLIC-DISTRIBUTION BLOCKER`.

### `TC-009/R1/F-03` — MINOR — Documentation / compatibility transparency

* **Affected path / member:** `README.md`, `docs/COMPATIBILITY.md`.
* **Evidence (independent review):** Declared ranges honestly distinguish supported constraints from verified combinations, but neither document discloses F-01's ordinary-install Typer `stderr` warning.
* **Acceptance criterion impact:** no acceptance criterion violated; complements F-01.
* **Reviewer disposition:** does not block TC-009 acceptance; does not independently block public distribution (covered by the F-01 decision). Scope: `README.md` in scope, `docs/COMPATIBILITY.md` outside TC-009 scope. Recommended: bundle with F-01 remediation if authorized.
* **Acceptance-record status:** `RETAINED — ACCEPTED, NOT REMEDIATED`.

### `TC-009/R1/F-04` — INFORMATIONAL — Environment / evidence

* **Affected path / member:** Local Windows / Python `3.14.5` only.
* **Evidence (independent review):** `.venv` Python `3.14.5`; no Linux/macOS or Python 3.11–3.13 execution occurred.
* **Acceptance criterion impact:** OD-01 Tier-1 evidence remains `[UNVERIFIED]`; local evidence is Tier 2 only.
* **Reviewer disposition:** does not block TC-009 acceptance or public distribution by itself. Recommended: proceed to the J-3 Git/CI stage for Tier-1 evidence under separate authorization.
* **Acceptance-record status:** `RETAINED — ACCEPTED, NOT REMEDIATED`.

### `TC-009/R1/F-05` — INFORMATIONAL — Governance / CI hardening

* **Affected path / member:** `.github/workflows/compatibility.yml`.
* **Evidence (independent review):** Static constrained-textual validation only (no YAML parser installed); action references are exact release tags, not commit-SHA pins. Static configuration is valid; live CI is pending.
* **Acceptance criterion impact:** none blocking.
* **Reviewer disposition:** does not block TC-009 acceptance or public distribution. Recommended: accept; optional future SHA pinning.
* **Acceptance-record status:** `RETAINED — ACCEPTED, NOT REMEDIATED`.

### `TC-009/R1/I-03` — INFORMATIONAL — Reviewer-side incidental cache write

* **Affected path / member:** `.hypothesis/constants/b5390319d7f62efc` (158 B).
* **Evidence (independent review):** The independent pytest reproduction added one self-ignored Hypothesis constants cache file (15 → 16 files); Git status was unchanged (36 `-uall` entries, 0 staged); the file was intentionally left untouched to comply with the no-cleanup restriction. It is not source, governance, or sensitive content.
* **Acceptance criterion impact:** none.
* **Reviewer disposition:** does not block TC-009 acceptance or public distribution. Recommended: no action; noted in the audit trail.
* **Acceptance-record status:** `RETAINED — ACCEPTED, NOT REMEDIATED`.

## 5. Governance status after acceptance

| Item | Status |
|---|---|
| `TC-009` | `ACCEPTED WITH FINDINGS — OWNER-RATIFIED` (2026-12-30) |
| Independent review R1 verdict | `APPROVED WITH FINDINGS` (0 BLOCKER, 2 MAJOR, 1 MINOR, 3 INFORMATIONAL) |
| `TC-009/R1/F-01` | `RETAINED — UNRESOLVED MAJOR PUBLIC-DISTRIBUTION BLOCKER` |
| `TC-009/R1/F-02` | `RETAINED — UNRESOLVED MAJOR PUBLIC-DISTRIBUTION BLOCKER` |
| `TC-009/R1/F-03` | `RETAINED — ACCEPTED, NOT REMEDIATED` |
| `TC-009/R1/F-04` | `RETAINED — ACCEPTED, NOT REMEDIATED` |
| `TC-009/R1/F-05` | `RETAINED — ACCEPTED, NOT REMEDIATED` |
| `TC-009/R1/I-03` | `RETAINED — ACCEPTED, NOT REMEDIATED` |
| Public-distribution readiness | `NOT ESTABLISHED` — F-01 and F-02 remain unresolved MAJOR blockers |
| `CP-06` closure | `NOT YET AUTHORIZED` |
| Commit / push / live CI | `NOT AUTHORIZED BY THIS RECORD` — separate Owner decision required |
| `OD-04` publication prohibition | `UNCHANGED` |

Predecessor state carried forward unchanged: `CP-04` and `CP-05` remain `CLOSED — OWNER-APPROVED`; `TC-007` remains `ACCEPTED WITH FINDINGS`; `TC-008` remains `ACCEPTED WITH FINDINGS — OWNER-RATIFIED`; all 11 TC-008 R1 findings remain `RETAINED — ACCEPTED, NOT REMEDIATED`; CP-05 audit observations `CP05-AUDIT/R1/I-01` and `I-02` remain recorded.

## 6. Explicit non-authorizations

This acceptance does **not** authorize:

* Remediation of `TC-009/R1/F-01` or `TC-009/R1/F-02` (or any other finding).
* `git add`, commit, push, fetch, pull, checkout/switch, reset, clean, stash, restore, rebase, merge, or cherry-pick.
* Triggering live GitHub Actions compatibility CI.
* Rebuilding distribution artifacts, installing dependencies, or altering the environment.
* PyPI or TestPyPI reservation, upload, or publication; GitHub Release creation; any external artifact upload.
* Final `CP-06` closure.

The next governance action remains a **separate Owner decision** on Git commit/push scope under J-3. `OD-04`'s restriction on external package publication remains unchanged.

## 7. Source references

* Project Owner's explicit acceptance decision dated 2026-12-30 (`America/Bogota`): `TC-009 ACCEPTED WITH FINDINGS — OWNER-RATIFIED` (**Owner Decision**; no signature, exact time, commit hash, or execution result is fabricated).
* Independent Technical Review R1 (authoritative findings source): `C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-tc009-r1-review\TC-009-R1-REVIEW-REPORT.md` (32,019 B, SHA-256 `6b878d7a416e9ce8cd3c7cb863300b62ced58f427b120a0b17a57add5e72ae44`).
* Builder implementation report (supporting evidence): `C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-tc009-implementation\TC-009-IMPLEMENTATION-REPORT.md` (34,392 B, SHA-256 `e3ffabb7836754d4eddce9feb4ef4c5a040e8d2e12c73ff3a9a59bb2461035ba`).
* `cp-06/CP-06-OWNER-DECISIONS.md` (J-2/J-3 ratification record); `cp-05/CP-05-CLOSURE-RECORD.md` (predecessor closure); `task-cards/TC-009-reference-integration-example-and-release-verification.md`.

## 8. Change-control and supersession rules

* This record is **append-only governance history**. Future decisions that supersede this acceptance or any finding classification must be separately dated and recorded; this ratification and the six independent findings must **not** be erased, rewritten, downgraded, or silently weakened.
* Nothing in this record modifies `OD-01`–`OD-04`, `ADR-0001`–`ADR-0010`, the task cards, the independent review, or any other governance document; those sources remain unchanged.
* This record accepts the TC-009 implementation with findings. It does not declare the distribution publicly acceptable, authorize any Git or CI action, or close CP-06.
