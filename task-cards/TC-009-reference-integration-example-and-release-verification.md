# Task Card: TC-009

## 1. Identification
* **Task ID:** `TC-009`
* **Title:** Reference Typer Example, Final Documentation, CI Compatibility Matrix, and Clean-Venv Release Verification
* **Priority:** P1 (High)
* **Target Checkpoint:** `CP-06` (Distribution Readiness Exit Gate)
* **Status:** `IMPLEMENTED — FINAL-HEAD CI FAILED — REMEDIATION R1 IN PROGRESS` *(`TC-008` / `CP-05` closure confirmed from canonical records; the implementation exists and passed hosted validation at published head `fe608a6` (run `53068257076`), but the first final-head run `53221420749` at `3650b7a` failed on two documentation/test-contract tests — see J-3 Step-4 evidence. Corrective Option A remediation is prepared locally; its local commit, publication, a new hosted verification run, CP-06 gate re-confirmation, and J-3 Step-5/6 decisions remain pending and separately authorized.)*

## 2. Purpose
* **Objective:** Create `examples/task_runner_cli.py`, finalize `README.md`, author the GitHub Actions compatibility workflow (`.github/workflows/compatibility.yml`) and matrix test suite (`tests/test_compatibility_matrix.py`) (`F-06`), build `sdist` and `wheel` distributions, validate metadata via `twine check`, and verify isolated wheel installation using the cross-platform Python `tempfile.TemporaryDirectory` procedure (`F-13`). **Implementation completed locally**; `AC-DIST-01`–`04`, F-01/F-02 formal closure, local fresh sdist/wheel audits and dual isolated installs are evidenced in `cp-06/CP-06-EVIDENCE-AND-OWNER-DECISIONS.md` and `cp-06/evidence/`. Hosted POSIX validation passed at published head `fe608a6` (run `53068257076`). The four local closure/documentation commits were then published and the automatic final-head run `53221420749` at `3650b7a0e241877dd5ba693dc2106742cb3e33d9` **FAILED** (two deterministic documentation/test-contract failures in `tests/test_compatibility_matrix.py` in all six Tier-1 cells; `cp-06/evidence/J3-STEP4-FINAL-HEAD-CI-EVIDENCE-R1.md`) — a test/doc-contract drift, not a runtime regression. The Option A corrective remediation (evidence-aware compatibility tests + documentation reconciliation) is prepared locally and awaits separate Owner commit/push authorization; the remediation-head hosted verification run, independent J-3 Step-5 inspection, CP-06 gate re-confirmation, and J-3 closure ratification remain `[PENDING]`. Publication remains prohibited under `OD-04` until separate post-`CP-06` Owner authorization.
* **Requirements Covered:** `FR-001`, `PKG-001`, `CMP-001`
* **Related ADRs / Decisions:** `ADR-0003` (`Accepted`), `ADR-0009` (`Accepted`), `ADR-0010` (`Accepted`), `OD-01` Option A (`[OWNER-RATIFIED]`), `OD-04` Option A (`[OWNER-RATIFIED]`)

## 3. Target Areas & File Ownership (`F-06`, `F-08`, `F-13`)
* **Target Areas (Create / Modify):**
  * `examples/task_runner_cli.py` (create)
  * `README.md` (final update — installation, quickstart, `--output`, confirmation, exit codes, discovery)
  * `tests/test_example_integration.py` (create)
  * `.github/workflows/compatibility.yml` (create at the repository root with commands executing from that root — `[PROPOSED]` CI matrix workflow per `F-06`)
  * `tests/test_compatibility_matrix.py` (create — validates workflow YAML, `pyproject.toml` bounds, and `os.linesep`-independent LF output)
* **Out of Scope:** Publishing or reserving packages on PyPI before explicit post-`CP-06` owner authorization (`OD-04` Option A `[OWNER-RATIFIED]`), or claiming remote GitHub Actions cells have passed prior to live CI execution.

## 4. Dependencies
* **Predecessor Task Cards:** `TC-008` (Mandatory — `CP-05` MVP acceptance gate).

## 5. Acceptance Criteria
1. **Given** `examples/task_runner_cli.py`, **When** tested across `--cliforge-discover`, legacy `auto` vs. `--output json` (`exit_code=6`), structured JSON output (`exit_code=0`), confirmation without `--yes` (`exit_code=4`), and confirmation with `--yes` (`exit_code=0`), **Then** all behaviors conform to `docs/CLI_PROTOCOL.md` (`AC-DIST-03`).
2. **Given** `uv run python -m build`, **When** `dist/cliforge-0.1.0.tar.gz` and `dist/cliforge-0.1.0-py3-none-any.whl` are inspected, **Then** `twine check dist/*` exits `0`, `cliforge/py.typed` is present in the wheel, and `tests/` + `examples/` are excluded (`AC-DIST-01`, `AC-DIST-02`, `AC-DIST-04`).
3. **Given** the cross-platform `tempfile.TemporaryDirectory` clean-venv verification script (`docs/TESTING.md` §4 / `F-13`), **When** run on POSIX or Windows, **Then** `import cliforge` (without loading `typer`) and `examples/task_runner_cli.py --cliforge-discover` succeed from outside the repository root and the temporary directory is cleaned up automatically (`AC-PKG-02`, `AC-DIST-03`).
4. **Given** `.github/workflows/compatibility.yml` (`[PROPOSED]`) and `tests/test_compatibility_matrix.py` (`F-06`), **When** validated, **Then** the workflow implements `OD-01` Option A `[OWNER-RATIFIED]`: blocking Tier-1 matrix cells for `ubuntu-latest` and `macos-latest` across Python `3.11`–`3.13`, Windows classified as Tier-2 best-effort in `v0.1` (not promoted to a blocking Tier-1 cell), and Python `3.14` marked `continue-on-error: true`; `tests/test_compatibility_matrix.py` passes (`exit_code=0`). Live workflow execution at published head `fe608a6` is `[VERIFIED]` (run `53068257076`: six Tier-1 POSIX cells + Ubuntu `3.14` `489 passed / 0 failed / 0 skipped`; three Windows Tier-2 jobs failed with preserved `CI-WINDOWS-01`). Final-head run `53221420749` at `3650b7a` executed and **FAILED** on this very matrix suite (two documentation/test-contract tests, `2 failed / 487 passed` per Tier-1 cell); the remediation R1 revision restores a coherent strict evidence-table contract, and the remediation-head hosted rerun remains `[PENDING]`.
5. **Given** `src tests examples` (Phase 2 — `F-10`), **When** `ruff check`, `ruff format --check`, `mypy --strict`, and `pytest --cov=cliforge` run, **Then** all exit `0` (`AC-PKG-04`).

## 6. Validation Commands (Phase 2 & Cross-Platform Clean-Venv — `F-10` & `F-13`)
```bash
uv run ruff check src tests examples
uv run ruff format --check src tests examples
uv run mypy --strict src tests examples
uv run pytest --cov=cliforge --cov-report=term-missing
uv run python -m build
uv run twine check dist/*
uv run python -c '
import pathlib, subprocess, sys, tempfile, zipfile

wheels = sorted(pathlib.Path("dist").glob("cliforge-*.whl"))
assert len(wheels) == 1, f"Expected 1 wheel, found {wheels}"
wheel = wheels[0].resolve()
example = pathlib.Path("examples/task_runner_cli.py").resolve()

with zipfile.ZipFile(wheel) as zf:
    names = set(zf.namelist())
    assert "cliforge/py.typed" in names
    assert not any(n.startswith(("tests/", "examples/")) for n in names)

with tempfile.TemporaryDirectory(prefix="cliforge-clean-venv-") as tmpdir:
    venv_dir = pathlib.Path(tmpdir) / "venv"
    subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True)
    bin_dir = "Scripts" if sys.platform == "win32" else "bin"
    py = venv_dir / bin_dir / ("python.exe" if sys.platform == "win32" else "python")
    subprocess.run([str(py), "-m", "pip", "install", "--quiet", str(wheel)], check=True)
    subprocess.run(
        [str(py), "-c", "import sys, cliforge; assert cliforge.__version__ == \"0.1.0\"; assert \"typer\" not in sys.modules"],
        cwd=tmpdir,
        check=True,
    )
    subprocess.run([str(py), str(example), "--cliforge-discover"], cwd=tmpdir, check=True)
print("CLEAN-ENV VERIFICATION PASSED")
'
```
