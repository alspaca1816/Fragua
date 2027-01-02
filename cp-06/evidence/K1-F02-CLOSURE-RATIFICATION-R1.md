# K1 — Owner Ratification Record: Formal Closure of `TC-009/R1/F-02` (R1)

* **Record type:** external owner-decision artifact (outside repository; no repository governance file modified by this record).
* **Decision date:** 2027-01-01 · **Timezone:** `America/Bogota` · **Exact approval time: not supplied** (none invented).
* **Authority statement (verbatim intent):** K1 is RATIFIED — formally close `TC-009/R1/F-02` based on the submitted A–O evidence package and its fresh independent review.

## 1. Disposition

**`TC-009/R1/F-02` — FORMALLY CLOSED** (2027-01-01, `America/Bogota`; exact time not supplied).

Basis (Reports C–J, byte-preserved): bounded allow-list `[tool.hatch.build.targets.sdist] only-include = ["src/cliforge"]`; fresh sdist 34,013 B `eaca340a…` (15 members; `tests/`, `docs/`, `examples/` per D4 and all original problematic paths absent), fresh wheel 39,683 B `a5167572…`; secret scan 0 hits; Twine PASSED both (exit 0); isolated wheel and sdist installations ALL_PASS 20/20 strict smoke each; focused tests 14 passed; fresh independent review `F02-REMEDIATION-INDEPENDENT-REVIEW-R1.md` — **APPROVED WITH FINDINGS**, technical remediation VALIDATED.

## 2. Retained independent-review findings (separate, non-blocking — NOT erased, downgraded, or accepted-as-resolved)

| ID | Severity | Status under K1 |
|---|---|---|
| `F02-REM-REV-01` | INFORMATIONAL | **RETAINED** — artifacts built from working tree incl. G4 docstring edit; hash provenance to be recorded on commit composition |
| `F02-REM-REV-02` | INFORMATIONAL | **RETAINED** — unpinned `hatchling` build dependency; audited member list is proof for these artifacts |
| `F02-REM-REV-03` | INFORMATIONAL | **RETAINED** — Tier-2 (Windows/3.14.5) local evidence; hosted POSIX rerun still required before CP-06 closure/publication |
| `F02-REM-REV-04` | MINOR | **RETAINED** — focused-test/Twine log brevity (evidence hygiene) |

These remain open informational/hygiene items in the finding register; closure of F-02 does not resolve them.

## 3. Effect on other governance items

* `TC-009/R1/F-01` — FORMALLY CLOSED (prior phase, 2027-01-01).
* **CP-06 remains `PARTIALLY COMPLETE`** — not closed. **J-3 remains pending** — not performed.
* Hosted POSIX rerun at the final committed head, gate re-confirmation, and J-3 ratification remain outstanding before any CP-06 closure; publication remains prohibited under `OD-04`.
* All other findings (`F-REV-01`, `F-REV-03`–`05`, `F-REV02-REV-01`–`04`, `CI-WINDOWS-01`, `TC-009/R1/F-03`–`F-05`/`I-03`, `F01-REV-01/02`, `F01-REV-03/04/05`) preserved unchanged.

## 4. Commit authorization exercised (two separate local commits; no push)

1. `docs(adr): record formal closure of TC-009/R1/F-01` — `adr/ADR-0003-python-and-typer-compatibility-matrix.md` only.
2. `build: restrict sdist to cliforge package source` — `pyproject.toml` only.

A–O evidence artifacts preserved byte-for-byte (hashes in `F01F02-remediation-final-integrity-r1.md`).
