# Independent Review R1 — `TC-009/R1/F-02` Remediation ONLY (sdist narrowing)

* **Reviewer identity / model:** Muse Ember 1.1 Free (`opencode/muse-ember-1.1-free`), acting as a fresh,
  isolated, strictly read-only subagent reviewer.
* **Isolated-context confirmation:** No prior involvement in TC-009, D-A, G4-B, F-REV-02, or this remediation
  is claimed or relied upon. Every load-bearing claim below was derived in this session from primary sources
  inspected directly (§2). No repository file, Git/PR/CI state, ADR, artifact, venv, or prior external artifact
  was modified. Nothing was rebuilt or reinstalled; no tests were run. Reviewer execution was limited to
  read-only `git status/diff/show`, full file reads, in-memory `tarfile`/`zipfile` listing/hashing/scanning
  (`python -B`, bytecode writing disabled, scripts fed on stdin — no script files created), and read-only
  file inspection of the two pre-existing venvs' `site-packages` (no imports from them). The sole write is
  this report.
* **Repository:** `C:\Users\LENOVO\Desktop\Test-Prototipes\CLIForge`, branch
  `validation/g4-b-hosted-posix-2026-12-31`, published HEAD `fe608a6ae8c35e65d79c5a621255aef2392fc406`
  (reviewer-confirmed via `git branch --show-current` / `rev-parse HEAD`). Working tree at review time
  (preserved untouched): 5 modified tracked files, 0 staged — the 3 pre-existing G4 governance edits
  (`AGENTS.md`, `docs/ARCHITECTURE.md`, `src/cliforge/adapters/typer.py` docstring), the ADR-0003 F-01
  closure bullet (separately reviewed; §5/Q10 checks F-02 conflation only), and `pyproject.toml` (under
  review) — plus 3 untracked entries (`.zcode/plans/plan-sess_144be082-….md`, `dist/cliforge-0.1.0-py3-none-any.whl`,
  `dist/cliforge-0.1.0.tar.gz`).
* **Owner authorization basis (as commissioned; exact time not supplied):** D3 keep F-02 open, authorize
  bounded remediation; D4 EXCLUDE `examples/` from sdist (overriding the prior reviewer's include
  recommendation); D5 require independent archive auditing, secret checks, Twine validation, isolated
  wheel/sdist installations, and fresh independent review; D7 defer publication.

## 1. Verdict (up front)

**`APPROVED WITH FINDINGS`** — 0 BLOCKER, 0 MAJOR remaining in remediation scope; 4 INFORMATIONAL findings
(§6), none requiring correction before the Owner disposition.

**F-02 technical-remediation determination: TECHNICAL REMEDIATION VALIDATED** for the reviewed configuration
and fresh artifacts. The narrowed sdist, metadata, hygiene, Twine, and both isolated-install paths are
independently established on current evidence. **Formal closure of `TC-009/R1/F-02` remains solely an Owner
decision — this reviewer does not close F-02**, and nothing here authorizes commit/push, hosted CI, CP-06
closure, or publication (D7/OD-04 unchanged).

## 2. Sources inspected and exact reviewed artifacts

### 2.1 Fresh artifacts (reviewer-hashed/listed this session)

| Artifact | Bytes | SHA-256 | Members |
|---|---:|---|---:|
| `f02-fresh-dist/cliforge-0.1.0.tar.gz` | 34,013 | `eaca340a7464c3a2a2962527b1a2129cbf58ca5b35c1d7a7f86387e11d9e6424` | **15** |
| `f02-fresh-dist/cliforge-0.1.0-py3-none-any.whl` | 39,683 | `a516757284af32ae591016c1d905e821434818d990d4256e96dc3c54ec2880b8` | **15** |
| Historical `dist/cliforge-0.1.0.tar.gz` (preservation check) | 310,389 | `950eeb8164204dde3c9f0fc891a6e9128cd7d6b9be1c16d6fcd524ce8412f34f` | — (unchanged) |

Exact fresh sdist members (reviewer `tarfile` listing):

```
cliforge-0.1.0/src/cliforge/__init__.py        cliforge-0.1.0/src/cliforge/_version.py
cliforge-0.1.0/src/cliforge/confirmation.py    cliforge-0.1.0/src/cliforge/core.py
cliforge-0.1.0/src/cliforge/discovery.py       cliforge-0.1.0/src/cliforge/errors.py
cliforge-0.1.0/src/cliforge/exit_codes.py      cliforge-0.1.0/src/cliforge/output.py
cliforge-0.1.0/src/cliforge/py.typed           cliforge-0.1.0/src/cliforge/testing.py
cliforge-0.1.0/src/cliforge/adapters/__init__.py
cliforge-0.1.0/src/cliforge/adapters/typer.py
cliforge-0.1.0/README.md                       cliforge-0.1.0/pyproject.toml
cliforge-0.1.0/PKG-INFO
```

Exact fresh wheel members (reviewer `zipfile` listing): the same 12 `cliforge/` paths (`py.typed` included)
plus `cliforge-0.1.0.dist-info/{METADATA,WHEEL,RECORD}`. Wheel `WHEEL` line: `Generator: hatchling 1.33.0`,
`Tag: py3-none-any`.

Reviewer byte-comparisons: all 12 embedded sdist `src/cliforge/**` files are **byte-identical** to the
current working tree; embedded `README.md` (13,880 B) and `pyproject.toml` (788 B) are byte-identical to
the working tree, and the embedded `pyproject.toml` contains the new
`[tool.hatch.build.targets.sdist] only-include = ["src/cliforge"]` section (also
`"typer==0.29.3"`). Embedded `PKG-INFO` and wheel `METADATA` both carry only:
`Requires-Dist: pydantic<3.0.0,>=2.5.3`, `Requires-Dist: typer==0.29.3` (plus `Name: cliforge`,
`Version: 0.1.0`, `Requires-Python: >=3.11`).

### 2.2 Configuration under review

* Working-tree `pyproject.toml`: **788 B**, SHA-256
  `51a2f4adfb02d226d90b1ceddbf1daa66fb73ea815482d2a2bd695a3287d8f4f` (reviewer `Get-FileHash`).
* HEAD `pyproject.toml`: **722 B**, SHA-256
  `6fb72d9c8f83d1bce8887b0f5b392e205850fcb5f7fb2cfb311ed160cd4c0ba2` (reviewer `git show` + hash).
* `git diff -- pyproject.toml` (reviewer-run): exactly `+3` lines, no deletions —

  ```toml
  [tool.hatch.build.targets.sdist]
  only-include = ["src/cliforge"]
  ```

  inserted after the untouched `[tool.hatch.build.targets.wheel] packages = ["src/cliforge"]` (ll.30–34
  of working tree). No other `pyproject.toml` change.

### 2.3 Documents / evidence read in full (or in the mandated sections)

* Original defect: `TC-009-R1-REVIEW-REPORT.md` §A l.23, §H, §K (F-02 row), §L Q3;
  `cp-06/TC-009-OWNER-ACCEPTANCE.md` §4 F-02 (ll.52–58), §5–§6.
* Prior F-02 review: `F02-INDEPENDENT-REVIEW-R1.md` (verdict `REVISE — BLOCKING FINDINGS` on closure-now;
  `F02-REV-01..04`; §7 manifest incl. its `examples/` include recommendation at l.235–236, superseded by D4);
  `F02-original-finding-recovery-r1.md`; `F02-technical-investigation-r1.md`;
  `F01-F02-minimal-remediation-manifests-r1.md` §G.2.
* Hatchling 1.33.0 source from the uv cache copy
  (`…\uv\cache\archive-v0\3WCkzXriD03UhuWw\`, dist-info `METADATA` confirms `hatchling 1.33.0`):
  `builders/sdist.py` (357 lines; SHA-256 `46a5c65e…a9130`), `builders/config.py`
  (SHA-256 `f4ed3f77…f7b34`), `builders/plugin/interface.py` (SHA-256 `fa0b9725…612d5e`) — relevant
  line ranges cited in Q5.
* Builder evidence: `f02_audit.py` + `f02-audit-results.json` (788 B-class JSON; hashes/members above);
  `f02-fresh-build.log` (1,876 B); `f02-twine.log` (518 B); `f02-focused-tests.log` (204 B);
  `f02-wheel-install.log`, `f02-sdist-install.log`, `f02-wheel-smoke.log`, `f02-sdist-smoke.log`,
  `f02_smoke.py` (90 lines); venv create/pipup logs (0–840 B, largely empty — not relied upon);
  ADR-0003 working-tree diff.

## 3. Mandated questions

### Q1 — Original defect accurately understood? **Yes — VERIFIED.**
Original `TC-009/R1/F-02` (MAJOR, upgraded from Builder MINOR): default Hatchling sdist 310,389 B
`950eeb81…`, **93 members**, sweeping in `.hypothesis/`×15 caches, `.zcode/` agent plan (host-local absolute
path), `cp-02/`–`cp-06/` governance records, `task-cards/`×9, `AGENTS.md`, `backlog.md`, `adr/`×10,
`tests/`×23, `examples/`×1, `docs/`×7, `.github/`×1, `uv.lock`. No credentials (127 keyword hits all
docs/redaction/synthetic fixtures). `AC-DIST-01/02/04`+`PKG-001` satisfied, so it did not block TC-009
acceptance, but **blocked eventual public distribution** until sdist selection narrowed in
`pyproject.toml` under a separate Owner decision. The prior review correctly found the defect
unremediated at `fe608a6…` (no sdist section; stale on-disk artifacts) and remains the baseline this
remediation must answer.

### Q2 — New manifest addresses it? **Yes — VERIFIED.**
The sole F-02 change is the allow-list above: `only-include = ["src/cliforge"]` on the sdist target.
Verified mechanism in Hatchling 1.33.0: `config.py:707–738` parses target `only-include` into an explicit
inclusion map; `interface.py:190–194` (`recurse_selected_project_files`) walks **only** that map via
`recurse_explicit_files` when `only_include` is non-empty (else whole-project walk — the original defect
path); `interface.py:178–188` then adds forced files on top. An allow-list (not denylist) is correctly
used: any future cache/agent/governance path outside `src/cliforge` is structurally excluded.

### Q3 — Required files present (`src/cliforge/**` 12, `README.md`, `pyproject.toml`, generated `PKG-INFO`)? **Yes — VERIFIED.**
Reviewer inventory (§2.1): exactly those 15 members — 12 package files (`__init__.py`, `_version.py`,
`confirmation.py`, `core.py`, `discovery.py`, `errors.py`, `exit_codes.py`, `output.py`, `py.typed`,
`testing.py`, `adapters/__init__.py`, `adapters/typer.py`), `README.md`, `pyproject.toml`, `PKG-INFO`.
All 12 byte-match the working tree (incl. version-source `_version.py`, so dynamic versioning survives).
`python -m build` also built the wheel **from the sdist** successfully (`f02-fresh-build.log`), an
independent proof the narrowed member set is sufficient.

### Q4 — `tests/`, `docs/`, `examples/` excluded (owner D4)? **Yes — VERIFIED (reviewer absence counts = 0 each).**
Also 0 for `.hypothesis`, `.zcode`, `cp-*`, `adr/`, `task-cards`, `AGENTS.md`, `backlog.md`, `.github`,
`uv.lock`. D4's exclusion of `examples/` overrides the prior reviewer's include recommendation
(`F02-INDEPENDENT-REVIEW-R1.md` l.235–236) by explicit Owner decision; the artifact conforms to D4.
Nothing required to build/install is lost (Q3/Q8).

### Q5 — Metadata handling correct (auto-generated `PKG-INFO`; `Requires-Dist: typer==0.29.3`)? **Yes — VERIFIED in backend source and in artifacts.**
`sdist.py:193–196`: `build_standard` unconditionally calls
`archive.create_file(core_metadata_constructor(...), "PKG-INFO")` after the file loop — `PKG-INFO` is
backend-generated, not a repo file and not governed by `only-include`. `sdist.py:330–353`
(`get_default_build_data`): force-include adds `pyproject.toml` (+ default config/build script if present),
the declared readme path (`README.md`), and any license files (none in this repo) — which is why
`README.md`/`pyproject.toml` correctly appear despite `only-include` naming only `src/cliforge`.
Embedded `PKG-INFO` and wheel `METADATA` (reviewer-read) both declare `typer==0.29.3` exactly; the stale
pre-D-A range `typer>=0.29.2,<1.0.0` is gone from fresh artifacts (also curing prior `F02-REV-02`).

### Q6 — No sensitive material (reviewer re-scan, classes/counts only)? **Yes — VERIFIED.**
Reviewer ran an independent read-only pattern scan over **all** text members of both fresh artifacts
(private-key blocks, AWS key IDs, Bearer/Basic values, quoted secret assignments, `.env` filenames,
host-local absolute paths, GitHub tokens, JWT-like strings). **Sensitive-pattern hits: 0 in sdist, 0 in
wheel** (consistent with `f02-audit-results.json` `secret_hits: []`). Only generic vocabulary words occur
(sdist: `token`×11, `password`×2; wheel: `token`×10, `password`×2) — redaction-domain code vocabulary in
`src/cliforge`, not assigned values; no contents are reproduced here. The original host-local-path class
is gone by construction (`.zcode/` excluded). Scan-pattern limits are acknowledged: this is a class-based
scan like the original 127-hit review, not a proof of absence of arbitrary strings; member confinement
to the 12 known package files + README + pyproject bounds the surface to previously-reviewed content.

### Q7 — Twine validation sufficient? **Yes, in combination — VERIFIED as far as it goes.**
`f02-twine.log` records `PASSED` for both fresh wheel and fresh sdist. As the prior review correctly
scoped, `twine check` validates metadata/long-description only — it is **not** hygiene or install proof.
Sufficiency here comes from the conjunction D5 required: Twine PASSED × member audit (Q3/Q4) × secret
scan (Q6) × isolated installs (Q8). No Twine warnings are recorded.

### Q8 — Both installation paths independently established? **Yes — VERIFIED.**
Separate venvs outside the repo (`f02-venv-wheel`, `f02-venv-sdist`), each Python 3.14.5 (local Tier-2
evidence; see finding F02-REM-REV-03):
* **Wheel:** `f02-wheel-install.log` — `Successfully installed … cliforge-0.1.0 … typer-0.29.3 …`.
* **Sdist:** `f02-sdist-install.log` — pip build isolation exercised end-to-end (install build deps →
  prepare metadata → `Building wheel for cliforge (pyproject.toml): finished` → created wheel
  39,683 B, SHA-256 `a5167572…880b8`, identical to the fresh wheel → `Successfully installed … typer-0.29.3`).
* **Smoke (both):** `f02_smoke.py` run under each venv — **20/20 PASS** in each log (`ALL_PASS`): origin in
  that venv's `site-packages` (distinct ORIGIN paths per log), version `0.1.0`, **typer exactly `0.29.3`
  asserted** (l.34), bare-import isolation (`typer`/`click` absent from `sys.modules`, l.35), `py.typed`
  present, discovery/plan/run-rejected(`CONFIRMATION_REQUIRED`, exit 4)/run-approved/status/fail
  (`COMMAND_ERROR`, exit 1) with **strict `json.loads` on stderr** (ll.48–59; no warning-stripping),
  run via `python -I -B` with `PYTHONPATH` removed, cwd outside repo.
* Reviewer's own read-only site-packages checks (no imports): both venvs contain exactly the 12
  `cliforge/` files (`py.typed` 0 B, `_version.py` = `0.1.0`), `cliforge-0.1.0.dist-info` with
  `Requires-Dist: typer==0.29.3`, and `typer-0.29.3.dist-info` (`Version: 0.29.3`).

### Q9 — Remediation minimal (single tracked file, 3 added lines)? **Yes — VERIFIED for F-02 scope.**
`git diff -- pyproject.toml`: 3 insertions, 0 deletions, one file (§2.2). The other four modified tracked
files in the working tree are the pre-existing/separate items enumerated in the header (3 G4 governance
edits + ADR-0003 F-01 bullet), not F-02 changes; `git diff --stat` attributes `pyproject.toml | 3 +++`
and nothing else to this remediation. No `src/`, test, workflow, lockfile, or dependency change was made
for F-02, and none is needed.

### Q10 — No unrelated behavior changed? **Yes — VERIFIED within F-02 scope.**
Wheel target config byte-untouched (diff context ll.30–31 unchanged); fresh wheel still 15 members with
the same 12 package paths; all package files byte-match the working tree (their content delta vs HEAD is
solely the pre-existing G4 docstring edit in `typer.py` — reviewer-confirmed docstring-only diff — plus
D-A metadata, neither introduced by this change). Focused tests: `f02-focused-tests.log` records
**14 passed** (see F02-REM-REV-04 on log thinness). ADR-0003 diff checked for conflation: the added
2027-01-01 bullet formally closes F-01 only and explicitly states "`TC-009/R1/F-02` remains open" —
no F-02 closure is claimed or implied there. Historical `dist/cliforge-0.1.0.tar.gz` hash verified
**unchanged** (`950eeb81…`, §2.1); no publication/commit/CI action taken (D7 respected). Overall
`git diff --numstat`: AGENTS 1/1, ADR-0003 2/1, ARCHITECTURE 1/1, pyproject 3/0, typer.py 11/2
(docstring) — consistent with the declared provenance of each file.

## 4. Evidence matrix (summary)

| Claim | Class | Basis |
|---|---|---|
| Original 93-member defect; no sdist config at HEAD `fe608a6…` | VERIFIED | TC-009 R1 §H/K; Owner Acceptance §4; prior F-02 review §§3–5 |
| Diff = only `+[tool.hatch.build.targets.sdist] only-include=["src/cliforge"]` | VERIFIED | Reviewer `git diff -- pyproject.toml`; HEAD vs working hashes (§2.2) |
| Fresh sdist = 15 members (12 src + README + pyproject + PKG-INFO); tests/docs/examples et al. = 0 | VERIFIED | Reviewer `tarfile` listing + byte-comparisons; `f02-audit-results.json` agrees |
| `PKG-INFO` auto-generated; README/pyproject force-included despite `only-include` | VERIFIED | Hatchling 1.33.0 `sdist.py:193–196, 330–353`; `config.py:707–738`; `interface.py:178–194` |
| Embedded/sdist+wheel `Requires-Dist: typer==0.29.3` | VERIFIED | Reviewer read of embedded `PKG-INFO`/`METADATA` |
| No sensitive-pattern hits in fresh artifacts | VERIFIED (class scan) | Reviewer scan: 0 sensitive; generic words only (Q6) |
| Twine PASSED both | VERIFIED (as logged) | `f02-twine.log`; scope limited per Q7 |
| Isolated wheel + sdist installs, 20/20 smoke each, typer==0.29.3 | VERIFIED | Install/smoke logs; `f02_smoke.py`; reviewer site-packages reads |
| Historical sdist untouched | VERIFIED | Reviewer re-hash `950eeb81…` |
| Hosted POSIX build/install with new config | UNVERIFIED (not yet run) | Config uncommitted; fresh evidence is local Windows/3.14.5 — F02-REM-REV-03 |
| Identity of the 14 focused tests | DERIVED (count only) | Log records count/exit, not names — F02-REM-REV-04 |

## 5. Findings register (this review)

| ID | Severity | Location / evidence | Required correction | Disposition |
|---|---|---|---|---|
| `F02-REM-REV-01` | INFORMATIONAL | Fresh artifacts were built from the dirty working tree (incl. pre-existing G4 `typer.py` docstring edit), not HEAD+`pyproject.toml` alone; embedded package files match the working tree. Hashes will change if the config is committed without those edits. | None for F-02 validity (path inventory/metadata conclusions unaffected). Record provenance when committing. | Accepted; non-blocking |
| `F02-REM-REV-02` | INFORMATIONAL | `[build-system] requires=["hatchling"]` unpinned; fresh isolated build resolved `hatchling==1.33.0` (`f02-fresh-build.log`, wheel `Generator:`). Future resolution could alter force-include semantics. | None within minimal scope; the audited member list is the proof for these artifacts. Pinning would be a separate change. | Accepted; non-blocking |
| `F02-REM-REV-03` | INFORMATIONAL | All fresh build/install/smoke evidence is Windows/Python 3.14.5 (Tier-2); no hosted POSIX run with the new sdist config exists yet (config uncommitted). Archive member paths are normalized (`/`-separated, reviewer-verified), so platform risk is low. | Hosted rerun remains required by governance before CP-06 closure/publication (D7), but is not required to validate the reviewed artifacts' technical remediation. | Accepted; non-blocking |
| `F02-REM-REV-04` | MINOR (evidence hygiene) | `f02-focused-tests.log` (204 B) records only `14 passed in 4.72s` — no command, test names, or explicit exit-code line; `f02-twine.log` likewise shows PASSED lines without an exit line. Test identity is DERIVED, not VERIFIED. | None blocking: pyproject parsing is independently exercised by the Hatchling builds and both smokes. Future logs should name the command/tests. | Accepted; non-blocking |

No credential exposure, no wheel defect, and no new F-02-scope defect was found. Original `F02-REV-01..04`
(prior review) are disposed as follows: REV-01 (unremediated config) — **remediated** by the reviewed
3-line change; REV-02 (stale artifacts) — **cured for the fresh artifact set** (current `typer==0.29.3`
metadata; historical files preserved and labeled by hash); REV-03 (no sdist audit/install evidence) —
**cured** by Q3/Q6/Q8 evidence; REV-04 (wheel clean) — **reaffirmed** (15 members, unchanged config).

## 6. Determination

* **Verdict: `APPROVED WITH FINDINGS`** (0 blocking; 1 MINOR evidence-hygiene + 3 INFORMATIONAL, §5).
* **`TC-009/R1/F-02` technical remediation: VALIDATED.** The single-file allow-list change produces a
  15-member sdist containing exactly the required distribution files, excludes `tests/`, `docs/`,
  `examples/` (per Owner D4) and all originally-problematic material, generates correct metadata
  (`PKG-INFO` auto-generation verified in Hatchling 1.33.0 source; `typer==0.29.3` embedded), passes
  Twine, contains no sensitive-pattern material on reviewer re-scan, and installs/smokes cleanly from
  both wheel and sdist in separate isolated venvs with strict stderr-JSON assertions.
* **Formal F-02 closure remains an Owner decision** (append-only successor record under its own ID,
  per Owner Acceptance §8 rules). This review does not close F-02, close CP-06, or authorize any
  commit, push, CI, or publication step; D7 deferral and OD-04 remain in force. The ADR-0003 F-01
  bullet's statement that F-02 "remains open" is consistent with this disposition and must be
  superseded only by that separate Owner record, not edited here.

## 7. Stop statement

Read-only review complete. No repository file, Git/PR/CI state, ADR, artifact, venv, or prior external
artifact was modified; nothing was rebuilt, reinstalled, or tested. The pre-existing G4 governance edits,
the ADR-0003 F-01 bullet, and the historical `dist/` artifacts are preserved untouched (historical sdist
hash re-verified `950eeb81…`). This report is the sole output:
`C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-ci-posix-01\F02-REMEDIATION-INDEPENDENT-REVIEW-R1.md`.
