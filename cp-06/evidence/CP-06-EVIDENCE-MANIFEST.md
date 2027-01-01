# CP-06 Durable Evidence Manifest (A–O + K1)

* **Source directory:** `C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-ci-posix-01\`
* **Destination:** `cp-06/evidence/` (byte-identical copies; source and destination SHA-256 + size verified equal for every row).
* **Secret scan:** **0 credential/secret hits** across all 16 files (private-key blocks, AWS/Bearer/Basic/GitHub tokens, JWT-like, credential assignments, `.env` names). Provenance-only absolute Windows host paths (`C:\Users\...`) remain in 6 copied reports (8 occurrences) as documented in independent review finding `R1-IND-01`; they contain no secrets and are preserved byte-identically.
* **Classification:** all 16 are authoritative closure/decision/review/validation reports suitable for permanent repository inclusion. External supporting scripts, logs, log archives, fresh artifacts, and venvs are **externally retained** (recorded by hash/result in these reports), not copied into the repository.

| ID | Filename | Size | Full SHA-256 | Purpose | Class | Durable destination | Retention |
|---|---|---:|---|---|---|---|---|
| A | `F01-formal-closure-record-r1.md` | 4,137 | `3cc5e2686129dc3a7c7d5431b49fae91ec372555fb33583d3360029bfc387fe4` | F-01 formal closure + owner acceptance (D1/D2) | Decision record | `cp-06/evidence/A` | REPO-DURABLE |
| B | `F01-CLOSURE-INDEPENDENT-REVIEW-R1.md` | 16,577 | `475c5f8d5190c2ae43af0b86f57feab1c14cc3698a9151b9b002676b7bc29cc9` | Independent F-01 closure review (APPROVED WITH FINDINGS) | Review report | `cp-06/evidence/B` | REPO-DURABLE |
| C | `F02-contract-manifest-verification-r1.md` | 3,695 | `7ca25e51830149b7675664776f776b3ccfdb9a3825bd98409fb1da457ae0af66` | F-02 original contract + Hatchling 1.33.0 manifest semantics | Verification report | `cp-06/evidence/C` | REPO-DURABLE |
| D | `F02-implementation-diff-report-r1.md` | 1,737 | `fe9daa1f5012b59f5b64453af2e1b5b78c65dbb4aa7b129159baafc15134ee8c` | Exact `pyproject.toml` +3-line diff | Implementation report | `cp-06/evidence/D` | REPO-DURABLE |
| E | `F02-fresh-build-integrity-report-r1.md` | 1,578 | `7a2b5f73feadb12c95ee6375a0f15487b7f4ba2f470679173073245b0094ee33` | Fresh sdist/wheel hashes + backend 1.33.0 | Build report | `cp-06/evidence/E` | REPO-DURABLE |
| F | `F02-archive-secret-audit-r1.md` | 2,135 | `96a7b9417de143160c94630e9cdaf914c4b2647fc2756f89b2c6890fbfaecdf8` | 15/15 membership + 0 secret hits | Audit report | `cp-06/evidence/F` | REPO-DURABLE |
| G | `F02-twine-validation-report-r1.md` | 782 | `0e4a5b81711f4a29be05bb8e2814f804c2f4c70df626ae27c72004faa2eb8a22` | Twine PASSED both, exit 0 | Validation output | `cp-06/evidence/G` | REPO-DURABLE |
| H | `F02-isolated-wheel-install-report-r1.md` | 1,501 | `150b744dd7c81e66e4911b459c330a0f2541e8128d6b844b39a29f36f1f49937` | Isolated wheel install, 20/20 strict smoke | Validation report | `cp-06/evidence/H` | REPO-DURABLE |
| I | `F02-isolated-sdist-install-report-r1.md` | 1,463 | `adfce08cfb529f269a60b7b0234e1bbbad75f40815f515420ad5d68ee559b0fd` | Isolated sdist install (build isolation), 20/20 strict smoke | Validation report | `cp-06/evidence/I` | REPO-DURABLE |
| J | `F02-REMEDIATION-INDEPENDENT-REVIEW-R1.md` | 21,020 | `d5830a893bc93b998e05d36f994c155657e6ac2c214c41e701f2b3405c50653d` | Fresh independent F-02 review (APPROVED WITH FINDINGS) | Review report | `cp-06/evidence/J` | REPO-DURABLE |
| K | `F02-owner-closure-decision-package-r1.md` | 2,695 | `f4e592aadc6054cae59fbbbdb0af3813ab30520ef61d7b1441281b27fe68d46c` | Pre-K1 Owner decision package (Decision K) | Decision package | `cp-06/evidence/K` | REPO-DURABLE |
| L | `CP06-audit-after-F01F02-validation-r1.md` | 2,250 | `2ffa57102d9cd3fa95cd77d68df0a508d79f59c392b2a6a46728b8c160495810` | CP-06 audit post validation | Audit report | `cp-06/evidence/L` | REPO-DURABLE |
| M | `finding-disposition-register-after-F01F02-r1.md` | 2,536 | `04e7e9ca52a6a32b1963bd6d0df388474d021fbe670e8b2085149156889d5135` | Finding dispositions (pre-K1) | Register | `cp-06/evidence/M` | REPO-DURABLE |
| N | `F01F02-remediation-final-integrity-r1.md` | 3,452 | `59b113341b7cab433276ab668b0ff2a7274ed056d6553da164c6f36724612392` | Phase integrity manifest | Manifest | `cp-06/evidence/N` | REPO-DURABLE |
| O | `F01F02-remediation-final-status-r1.md` | 1,947 | `4118ee55727055e18f0449a728c51f018b4b8aec3b1bceb20a96c8b7e4981684` | Phase final status | Status report | `cp-06/evidence/O` | REPO-DURABLE |
| K1 | `K1-F02-CLOSURE-RATIFICATION-R1.md` | 3,016 | `f60df7a7a0be28d172112a38da3c84416485097f6405dae934a7cf39b867032b` | K1 ratification: F-02 FORMALLY CLOSED, residuals retained | Decision record | `cp-06/evidence/K1` | REPO-DURABLE |
