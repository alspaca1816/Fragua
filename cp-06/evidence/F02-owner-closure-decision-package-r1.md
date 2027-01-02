# K — F-02 Owner Closure Decision Package (R1)

* **Date:** 2027-01-01 · **Status: PENDING Owner ratification — F-02 is NOT formally closed by this phase.**
* **Authorization basis:** D3 (bounded remediation), D4 (exclude `examples/`), D5 (independent validation) APPROVED 2027-01-01 `America/Bogota` (exact time not supplied). D7 defers publication.

## Completed evidence chain (VERIFIED)

Original contract + 93-member defect (Report C) → Hatchling 1.33.0 semantics incl. auto-generated `PKG-INFO` (Report C) → single-file allow-list `only-include = ["src/cliforge"]` (+3 lines, Report D) → fresh sdist 34,013 B `eaca340a…` / wheel 39,683 B `a5167572…` (Report E) → membership 15/15 exact, `tests/`/`docs/`/`examples/` + all governance/cache paths absent, secret scan 0 hits (Report F) → Twine PASSED both, exit 0 (Report G) → isolated wheel install ALL_PASS 20/20 (Report H) → isolated sdist install (build-isolation wheel identical hash) ALL_PASS 20/20 (Report I) → focused package tests 14 passed → **fresh independent review `F02-REMEDIATION-INDEPENDENT-REVIEW-R1.md`: APPROVED WITH FINDINGS** (0 blocking; technical remediation VALIDATED; 1 MINOR evidence-hygiene `F02-REM-REV-04`, 3 INFORMATIONAL `F02-REM-REV-01/02/03`).

## Decision requested of Owner

| Option | Effect |
|---|---|
| **K1 (recommended): Ratify formal closure of `TC-009/R1/F-02`** | Record append-only closure under F-02's own ID (successor acceptance record; repository `cp-06/` successor or ADR-track entry only under separate commit authorization), citing Reports C–J. Technical remediation + independent validation conditions (QG-2…QG-6) are met. |
| K2: Accept remediation, defer formal closure | F-02 stays `VALIDATED — AWAITING RATIFICATION` until a later decision |
| K3: Require additional work | Specify exact scope (e.g., CI sdist-audit hardening `F02-REM-REV-03`, hatchling pin `F02-REM-REV-02`) — each needs its own authorization |

**Non-blocking residuals to acknowledge in any K1 entry:** `F02-REM-REV-01` (artifacts built from working tree incl. G4 docstring edit; hashes will change on commit composition), `F02-REM-REV-02` (unpinned hatchling build dep; audited member list is the proof for these artifacts), `F02-REM-REV-03` (Tier-2 local evidence only; hosted POSIX rerun still required **before CP-06 closure/publication**, not for F-02 technical validity), `F02-REM-REV-04` (focused-test log brevity).

**Explicitly not requested/authorized here:** commit/push of `pyproject.toml` (+ADR/G4 local edits), PR merge, hosted rerun trigger, CP-06 closure, any PyPI/release/tag operation (D7). F-02 formal closure (K1) and CP-06 closure remain distinct decisions.
