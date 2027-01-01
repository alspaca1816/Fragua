# F — Archive Membership and Secret Audit (R1)

* **Method (reproducible):** `f02_audit.py` (external) — `tarfile`/`zipfile` full member listing + regex scan of every decodable text member of both fresh artifacts; classes: private-key blocks, AWS keys, Bearer/Basic tokens, credential assignments, `.env` filenames, host-local absolute paths (`C:\Users\`, `/home/`), GitHub tokens, JWT-like strings. Full results `f02-audit-results.json`. Independently reproduced by fresh F-02 reviewer (own scan, 0 hits).
* **Limitations:** pattern-based scan (same classes/method as original 127-hit audit, which found only docs/fixtures); binary members excluded by design (both artifacts are text-only distributions — no binaries present); `RECORD` hashes excluded from text scan. No discovered-secret contents are reproduced anywhere (none found).

## Membership audit (VERIFIED)

**Sdist — 15 members (expected exactly):**
`src/cliforge/{__init__,_version,confirmation,core,discovery,errors,exit_codes,output,testing}.py`, `src/cliforge/py.typed`, `src/cliforge/adapters/{__init__,typer}.py` (12) + `README.md` + `pyproject.toml` + `PKG-INFO` (auto-generated, Hatchling 1.33.0 `sdist.py:193-196`).
**Absent (0 each):** `tests/` (was 23), `docs/` (7), `examples/` (1, per D4), `.hypothesis/` (15), `.zcode/` (1), `cp-02/`–`cp-06/`, `task-cards/` (9), `adr/` (10), `AGENTS.md`, `backlog.md`, `.github/`, `uv.lock`, caches/coverage. No unexpected generated files beyond PKG-INFO.

**Wheel — 15 members:** 12 package files under `cliforge/` (incl. `py.typed`) + `.dist-info/{METADATA,WHEEL,RECORD}`. No tests/examples/docs leakage. Fresh metadata: `Requires-Dist: typer==0.29.3`, `pydantic<3.0.0,>=2.5.3` (wheel METADATA and sdist PKG-INFO identical).

## Secret / sensitive-content audit (VERIFIED)

**0 hits** across both artifacts, all pattern classes, all members. Historical comparison: original problematic members (incl. `.zcode` host-path plan) eliminated by construction; synthetic-fixture noise classes no longer present because `tests/` is excluded.

**QG-4 (membership + secret leg) PASS** — see Report G for metadata leg.
