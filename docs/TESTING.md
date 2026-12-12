# CLIForge Testing and Validation Plan (`D5` — Reconciled)

## 1. Repository Test Baseline & Phase-Aware Quality Gates (`F-10`)
* **Original Audit Baseline vs. Current Repository Structure:** The original `CP-02` audit snapshot is `cbb1caead62b707f47395f2d9fbf0d0ce9b50be3` `[HISTORICAL]`, not current repository HEAD. The current repository structure is `[REPO-VERIFIED]`: `tests/fixtures/` contains the `5` golden JSON fixtures; `pyproject.toml`, `src/`, `tests/*.py`, `examples/`, and `.github/workflows/` do not exist yet (`[DEFERRED]` to `CP-03`–`CP-06`).
* **Runtime Execution State (`[UNVERIFIED]`):** Zero quality gates, unit tests, builds, or CI workflows have been executed yet.
* **Phase 1 Quality-Gate Commands (`CP-03`, `CP-04`, `CP-05` / `TC-001` through `TC-008`, before `examples/` exists):**
  ```bash
  uv sync --dev
  uv run ruff check src tests
  uv run ruff format --check src tests
  uv run mypy --strict src tests
  uv run pytest --cov=cliforge --cov-report=term-missing
  ```
* **Phase 2 Quality-Gate Commands (`CP-06` / `TC-009`, once `examples/task_runner_cli.py` exists):**
  ```bash
  uv sync --dev
  uv run ruff check src tests examples
  uv run ruff format --check src tests examples
  uv run mypy --strict src tests examples
  uv run pytest --cov=cliforge --cov-report=term-missing
  uv run python -m build && uv run twine check dist/*
  ```

---

## 2. Checkpoint Validation Architecture (`CP-03` through `CP-06`)

### 2.1 `CP-03` — Package Foundation (`TC-001`)

* **Runtime Environment Check (`ENV-01` `[UNVERIFIED]`):** Record live `python --version` (`>=3.11`), `uv --version`, and resolved `typer` / `pydantic` versions.
* **Package & Early Import Boundary (`tests/test_package_foundation.py` — `AC-PKG-01`, `AC-PKG-02`, `AC-PKG-03a`):** Verify `pyproject.toml` metadata, `py.typed`, and that bare `import cliforge` + PEP 562 `__getattr__` registry do not eagerly load `typer` or `click`.
* **Basic Typer Integration Smoke Fixture (`tests/test_typer_smoke.py`):** Verify installed `typer` instantiates a minimal `typer.Typer()` app and executes a command via `CliRunner`.

### 2.2 `CP-04` — Protocol Integration (`TC-002` through `TC-007`)

* **Core Streams (`TC-002`, `tests/test_core_streams.py`):** 24-case `(8 TTY states × 3 OutputMode)` matrix + closed stream check + `AC-PKG-03b` `cliforge.core` import boundary check.
* **Output Contracts (`TC-003`, `tests/test_output_contracts.py`):** Golden Fixture 1 (`result_deploy.golden.json`), complex Pydantic types, `\u001b` ESC escaping, `exit_code=5` with `0` bytes `stdout` on validation failure, `BrokenPipeError` guard, and `AC-PKG-03b` `cliforge.output` import check.
* **Errors & Exit Codes (`TC-004`, `tests/test_errors_and_exits.py`):** Golden Fixtures 2A–2C, all 9 `ExitCode` values, non-reserved `42` preservation, reserved collision `4` → `1` remapping, `SecretRedactor`, traceback suppression, and `AC-PKG-03b` `exit_codes`/`errors` import checks.
* **Confirmations (`TC-005`, `tests/test_confirmation.py`):** Interactive `"y"`/`"n"`/EOF via `stderr`/`stdin`, non-TTY without `--yes` (`exit_code=4`), `--yes` bypass, and `AC-PKG-03b` `cliforge.confirmation` import check.
* **Typer Adapter & Legacy Compatibility (`TC-006`, `tests/test_typer_adapter.py`, `tests/test_legacy_compat.py`):** Nested groups, `--help`, dual-position `--output`/`--yes` with leaf precedence (`OD-02` Option A `[OWNER-RATIFIED]`), arg validation (`exit_code=2`) before confirmation, legacy `human_only` under `auto` vs. `--output json` (`exit_code=6`), mid-execution legacy failure stream preservation (`AC-ERR-06`), and centralized `cliforge.__all__` + PEP 562 lazy export checks.
* **Command Discovery (`TC-007`, `tests/test_discovery.py`):** Golden Fixture 3 (`discovery_svc_ctl.golden.json`), hidden exclusion, `envvar`/secret redaction, `--cliforge-discover --output human`, `0` callback runs, 50-run determinism, and `AC-PKG-03b` `cliforge.discovery` import check.

### 2.3 `CP-05` — MVP Acceptance (`TC-008`)

* **Conformance & Property Tests (`tests/test_conformance.py`, `tests/test_determinism_properties.py`):** `StreamHarness` helpers, all `5` golden fixtures, and Hypothesis property tests.
* **Real OS Subprocess Tests (`tests/test_subprocess.py`):** Child processes via `subprocess.run([sys.executable, ...])` verifying piped `stdout` LF bytes, `stderr` JSON, `BrokenPipeError`, and OS exit codes.
* **Comprehensive Core-Module Boundary Regression Suite (`tests/test_architecture_boundaries.py` — `AC-PKG-03c` / `F-11`):** Isolated subprocess and AST import verification across all `6` completed core modules (`core`, `output`, `errors`, `exit_codes`, `confirmation`, `discovery`).
* **Documentation Consistency & Defect Triage (`tests/test_docs_consistency.py`):** Verifies `ARCHITECTURE.md` exports, `CLI_PROTOCOL.md` & `ADR-0006` codes, and all `45` criteria in `ACCEPTANCE_CRITERIA.md` match implementation with `0` open P0/P1 defects.

### 2.4 `CP-06` — Distribution Readiness & Compatibility Matrix (`TC-009` — `F-06` & `F-13`)

* **Reference Example & Final `README.md` (`tests/test_example_integration.py`):** Validates `examples/task_runner_cli.py` and `README.md`.
* **CI Compatibility Matrix (`.github/workflows/compatibility.yml` `[PROPOSED]` & `tests/test_compatibility_matrix.py`):** Validates the ratified `OD-01` Option A policy in the YAML workflow definition (`ubuntu-latest` & `macos-latest` × Python `3.11`–`3.13` as blocking Tier 1, Windows Tier 2 best-effort in `v0.1`, non-blocking `3.14`), `pyproject.toml` constraints, and `os.linesep`-independent LF (`\n`) JSON output. Workflow creation and execution remain future/unverified work.

---

## 3. Golden Fixtures (`tests/fixtures/` — `[REPO-VERIFIED]`)

1. `tests/fixtures/result_deploy.golden.json`
2. `tests/fixtures/error_confirmation_required.golden.json`
3. `tests/fixtures/error_unsupported_output.golden.json`
4. `tests/fixtures/error_output_validation.golden.json`
5. `tests/fixtures/discovery_svc_ctl.golden.json`

---

## 4. Authoritative Cross-Platform Clean-Environment Verification Procedure (`F-13`)

Both `docs/TESTING.md` and `TC-009` use the following single cross-platform Python `tempfile.TemporaryDirectory` verification command (works identically on Linux, macOS, and Windows without hardcoded `/tmp` paths or `rm -rf`):

```bash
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
    assert "cliforge/py.typed" in names, "Missing py.typed in wheel"
    assert not any(n.startswith(("tests/", "examples/")) for n in names), "Leaked tests/examples in wheel"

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
