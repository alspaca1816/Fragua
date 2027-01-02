# A — F-01 Formal Closure and Owner Acceptance Record (R1)

* **Finding:** `TC-009/R1/F-01` (MAJOR, public-distribution blocker; Builder MINOR upgraded by TC-009 R1 independent review)
* **Owner decisions:** D1 (formally close F-01 using verified D-A mitigation) + D2 (explicitly accept `F01-REV-01` and `F01-REV-02`) — **APPROVED 2027-01-01, `America/Bogota`; exact approval time not supplied** (no timestamp fabricated).
* **Repository record:** append-only bullet in `adr/ADR-0003-python-and-typer-compatibility-matrix.md` Amendment History (2027-01-01 entry; local working-tree change, **uncommitted** — no commit/push authorized this phase). HEAD ADR 3,900 B `cc494d82…` → working tree 5,971 B (per closure review; re-hash in final manifest).

## 1. Original acceptance criteria (VERIFIED — primary sources in Report A of prior phase)

Correct ordinary-install `UserWarning`-to-`stderr` contamination (clean structured `stderr`, `AC-ERR-01`/`CLI_PROTOCOL.md` §3) via **warning isolation OR narrowed `typer` bounds**, then **re-validate the clean install**; formal disposition under F-01's own ID by separate Owner decision. Mechanism: former `typer>=0.29.2,<1.0.0` let ordinary `pip install` resolve Typer `0.35.0`, triggering `_check_dependencies`' unverified-version `UserWarning` on every process.

## 2. D-A technical mitigation and supporting evidence (VERIFIED / DERIVED as labelled)

- `typer==0.29.3` exact: `pyproject.toml:12`, `uv.lock:342` specifier + `1420-1421` locked version, ADR-0003 Decision 2a; `uv lock --check` exit 0 (independent review).
- Ordinary conforming resolution cannot select Typer 0.35.0; with `0.29.3` installed the warning path (`found != _TYPER_VERIFIED`) is not taken — **DERIVED** for clean-venv version identity (hosted step uses `pip install --quiet` without direct version assertion).
- Hosted run `53068257076` at `fe608a6…`: all 6 Tier-1 cells + Ubuntu 3.14, 489 passed / 0 failed / 0 skipped; fresh wheel build, locked sync, isolated-wheel verification `CLEAN-INSTALL VERIFICATION PASSED`.
- Prior independent F-01 review (`F01-INDEPENDENT-REVIEW-R1.md`): **APPROVED WITH FINDINGS**, disposition *technically resolved awaiting formal owner ratification*.

## 3. Explicit residual acceptance (Owner D2)

* **`F01-REV-01` (MINOR, accepted residual):** broad runtime gate (`>=0.29.2,<1.0.0`, `_TYPER_MIN/_MAX`, `typer.py:45-47,149-162`) still warns-and-probes if a non-`0.29.3` Typer is force-present (unsupported host: `--no-deps`/override). Retained **by design** (consistent with ADR-0003 Decision 3 warning design; semantics pinned by tests; `F-REV02-REV-01` owner-authorized text-only scope). Distinct from ordinary conforming installation, where the exact pin selects `0.29.3` and no warning path is taken. Accepted explicitly — not marked nonexistent.
* **`F01-REV-02` (MINOR, evidence hygiene):** hosted clean-install `protocol_stderr()` (`compatibility.yml:117-124`) still defensively strips `UserWarning: CLIForge: Typer ` and never directly asserts clean-venv Typer version / fresh-wheel METADATA; version identity is **DERIVED**, not directly logged. Owner accepts this limitation as sufficient on the corroborated pin/lock/hosted evidence. (This phase's fresh isolated installs additionally asserted `typer==0.29.3` directly — see Reports H/I — without changing the historical characterization.)

## 4. Formal disposition

`TC-009/R1/F-01` — **FORMALLY CLOSED** effective with the ADR-0003 2027-01-01 entry, supported by fresh independent closure review `F01-CLOSURE-INDEPENDENT-REVIEW-R1.md` (**APPROVED WITH FINDINGS**, no blocking findings; closure SUPPORTED; QG-1 PASS). Historical Decisions 1/2/2a/3 and the 2026-12-31 amendment preserved verbatim (append-only; verified by `git diff`).

**Remaining independent findings (unchanged):** `TC-009/R1/F-02` (technical remediation validated this phase, formal closure awaiting Owner ratification — Report K), `F-REV-01`, `F-REV-03`–`F-REV-05` (accepted residuals), `F-REV02-REV-01`–`04` (accepted residuals), `CI-WINDOWS-01`, `TC-009/R1/F-03`–`F-05`/`I-03`. **CP-06 remains PARTIALLY COMPLETE.**
