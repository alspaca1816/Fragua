# D — F-02 Implementation and Exact Diff Report (R1)

* **Finding:** `TC-009/R1/F-02` · **Owner:** D3+D4 APPROVED 2027-01-01 (America/Bogota, exact time not supplied)
* **Baseline (VERIFIED):** `pyproject.toml` 722 B, SHA-256 `6fb72d9c8f83d1bce8887b0f5b392e205850fcb5f7fb2cfb311ed160cd4c0ba2`; no `[tool.hatch.build.targets.sdist]` section; wheel target `packages = ["src/cliforge"]` at lines 30–31.

## Exact change (only authorized file/section)

```diff
diff --git a/pyproject.toml b/pyproject.toml
index 40afe3d..ecc3154 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -30,6 +30,9 @@ path = "src/cliforge/_version.py"
 [tool.hatch.build.targets.wheel]
 packages = ["src/cliforge"]
 
+[tool.hatch.build.targets.sdist]
+only-include = ["src/cliforge"]
+
 [tool.pytest.ini_options]
 testpaths = ["tests"]
```

* **Semantics (VERIFIED, Report C):** Hatchling 1.33.0 sdist builder recurses only explicit `only-include` paths, then force-includes `pyproject.toml` + declared `README.md`, and auto-generates `PKG-INFO`. Allow-list structure — future untracked/cache/governance paths excluded by construction; no globs.
* **TOML validity:** proven by successful isolated builds (Report E) and focused tests parsing `pyproject.toml` (14 passed).
* **Untouched (VERIFIED by `git diff --stat`):** production source (except pre-existing local G4 docstring edit, preserved), tests, `uv.lock`, dependency declarations (`typer==0.29.3` line unchanged), CI workflows, README, architecture docs, wheel target. No other repository path modified for F-02.

**QG-3 PASS** — implementation matches approved manifest (incl. D4 examples exclusion); no unrelated modifications. Change remains **local/uncommitted** (no commit/push authorized).
