# N — Final Integrity Manifest (F-01 closure + F-02 remediation phase)

* **Date:** 2027-01-01 · **Repository:** `C:\Users\LENOVO\Desktop\Test-Prototipes\CLIForge`, branch `validation/g4-b-hosted-posix-2026-12-31`, HEAD `fe608a6ae8c35e65d79c5a621255aef2392fc406` (**unchanged — no commit/push**).

## 1. Authorized working-tree changes this phase (exactly 2 files)

| Path | Before | After | Change |
|---|---|---|---|
| `adr/ADR-0003-python-and-typer-compatibility-matrix.md` | HEAD 3,900 B `cc494d82…` | 5,971 B `05456d6b95c7d64fd3bfd7ba408f987000ddb78736912176d77943a29894f774` | One appended 2027-01-01 F-01 closure bullet (append-only; historical text verbatim) |
| `pyproject.toml` | 722 B `6fb72d9c…` | 788 B `51a2f4adfb02d226d90b1ceddbf1daa66fb73ea815482d2a2bd695a3287d8f4f` | +3 lines `[tool.hatch.build.targets.sdist] only-include=["src/cliforge"]` only |

Protected pre-existing state preserved: 3 G4 governance edits (`AGENTS.md f9465f03…`, `docs/ARCHITECTURE.md 34d041ea…`, `typer.py 4d43ace4…` docstring) + 3 untracked paths (`.zcode` plan, historical `dist/` sdist `950eeb81…` / wheel `c06683e7…` untouched). `git status`: 5 modified + 3 untracked; nothing staged; `main` `a9e57ab…` unchanged.

## 2. Fresh artifacts (outside repository, nothing uploaded)

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `f02-fresh-dist/cliforge-0.1.0.tar.gz` | 34,013 | `eaca340a7464c3a2a2962527b1a2129cbf58ca5b35c1d7a7f86387e11d9e6424` |
| `f02-fresh-dist/cliforge-0.1.0-py3-none-any.whl` | 39,683 | `a516757284af32ae591016c1d905e821434818d990d4256e96dc3c54ec2880b8` |

## 3. GitHub / publication state (VERIFIED final read-only check)

PR #1 `open`, `merged=False`, head `fe608a6…`, 2 commits / 12 files (+265/−37), 0 reviews/comments; latest run `53068257076` `success` at published head. **No** commit, push, PR-body/state change, merge, tag, release, CI trigger/change, or package-index upload occurred this phase (D7 honored). Fresh artifacts/venvs live only under external temp dir.

## 4. External deliverables A–O (hashes)

A `F01-formal-closure-record-r1.md` 4,137 `3cc5e268…` · B `F01-CLOSURE-INDEPENDENT-REVIEW-R1.md` 16,577 `475c5f8d…` · C `F02-contract-manifest-verification-r1.md` 3,695 `7ca25e51…` · D `F02-implementation-diff-report-r1.md` 1,737 `fe9daa1f…` · E `F02-fresh-build-integrity-report-r1.md` 1,578 `7a2b5f73…` · F `F02-archive-secret-audit-r1.md` 2,135 `96a7b941…` · G `F02-twine-validation-report-r1.md` 782 `0e4a5b81…` · H `F02-isolated-wheel-install-report-r1.md` 1,501 `150b744d…` · I `F02-isolated-sdist-install-report-r1.md` 1,463 `adfce08c…` · J `F02-REMEDIATION-INDEPENDENT-REVIEW-R1.md` 21,020 `d5830a89…` · K `F02-owner-closure-decision-package-r1.md` 2,695 `f4e592aa…` · L `CP06-audit-after-F01F02-validation-r1.md` 2,250 `2ffa5710…` · M `finding-disposition-register-after-F01F02-r1.md` 2,536 `04e7e9ca…` (full hashes in terminal listing).

## 5. Quality gates

QG-0 baseline **PASS** · QG-1 F-01 closure (record + APPROVED WITH FINDINGS review) **PASS** · QG-2 manifest vs Hatchling semantics **PASS** · QG-3 bounded implementation (+3 lines, 1 file) **PASS** · QG-4 archive/secret/Twine **PASS** · QG-5 dual isolated installs **PASS** · QG-6 fresh independent F-02 review APPROVED WITH FINDINGS (0 blocking) **PASS** · QG-7 dispositions accurate, CP-06 PARTIALLY COMPLETE **PASS** · QG-8 final integrity/authorization boundary **PASS**.
