# CLIForge Compatibility Specification (`v0.1` — Reconciled)

## 1. Evidence & Governance Notice (`F-06`)
This document strictly separates **declared compatibility constraints**, the **intended CI test-target matrix**, **actually executed verification (`[UNVERIFIED]`)**, and **untested forward-compatibility targets**.
* **No CI or Runtime Execution Has Occurred Yet (`[UNVERIFIED]`):** At the current `CP-02` specification stage (`cbb1caead62b707f47395f2d9fbf0d0ce9b50be3`), no `.github/workflows/` run or local Python runtime check (`ENV-01`) has executed. No platform or interpreter version is claimed as tested or verified.
* **Pending Owner Policy (`OD-01` `[PROPOSED]`):** Operating-system support tier policy (`OD-01`) remains under owner authority and has **not** been ratified.

---

## 2. Declared Package Compatibility Requirements (`[APPROVED]` / `ADR-0003` `[PROPOSED]`)
* **Python Runtime (`pyproject.toml`):** `requires-python = ">=3.11"` (`[APPROVED]`). Python `<3.11` (`3.8`, `3.9`, `3.10`) is explicitly unsupported.
* **Core Runtime Dependencies (`[APPROVED]` / `OD-03` `[PROPOSED]`):**
  * `pydantic >= 2.5.3, < 3.0.0`
  * `typer >= 0.29.2, < 1.0.0`
  * Zero standalone `click` dependency (`OD-03` `[PROPOSED]`: public Typer APIs + structural `typing.Protocol` duck-typing).
* **Text & Stream Encoding Contract (`[APPROVED]`):** All JSON protocol outputs use explicit UTF-8 encoding and LF (`\n`) line endings independent of host `os.linesep` or OS locale defaults.

---

## 3. Intended CI Test-Target Matrix (`[PROPOSED]` — Owned by `TC-009` at `CP-06`)

| Target Category | Platform / Interpreter | Policy Classification | Verification Mechanism (`TC-009`) | Current Verification Status |
|---|---|---|---|---|
| **Baseline Linux** | `ubuntu-latest` × Python `3.11`, `3.12`, `3.13` | Tier-1 Target (`OD-01` Option A `[PROPOSED]`) | `.github/workflows/compatibility.yml` (`ruff`, `mypy --strict`, `pytest`, `build`, `twine check`, isolated `venv` install) | **`[UNVERIFIED]`** (Workflow proposed; unexecuted) |
| **Baseline macOS** | `macos-latest` × Python `3.11`, `3.12`, `3.13` | Tier-1 Target (`OD-01` Option A `[PROPOSED]`) | `.github/workflows/compatibility.yml` (`ruff`, `mypy --strict`, `pytest`, `build`, `twine check`, isolated `venv` install) | **`[UNVERIFIED]`** (Workflow proposed; unexecuted) |
| **Windows Compatibility** | `windows-latest` × Python `3.11`–`3.13` | Tier-2 Best-Effort in `v0.1` (`OD-01` Option A `[PROPOSED]`; Tier-1 blocking if `OD-01` Option B chosen) | Cross-platform `tempfile.TemporaryDirectory` clean-venv procedure + `os.linesep`-independent LF/UTF-8 tests (`tests/test_compatibility_matrix.py`) | **`[UNVERIFIED]`** (Awaiting `OD-01` decision & execution) |
| **Forward-Compatibility Targets** | Python `3.14`, `3.15` | Forward-Compatible Target (`ADR-0003` `[PROPOSED]`) | Non-blocking CI job (`continue-on-error: true` for `3.14` in `.github/workflows/compatibility.yml`); `3.15` tracked as non-blocking target | **`[UNVERIFIED]` — Untested** |
| **Legacy Python** | Python `< 3.11` (`3.8`–`3.10`) | Explicitly Excluded | Enforced via `requires-python = ">=3.11"` in `pyproject.toml` | **Excluded by Design** |

---

## 4. Compatibility Verification Lifecycle
1. **`CP-03` (`TC-001`):** Local builder records live `python --version` (`>=3.11`), `uv --version`, and resolved `typer`/`pydantic` versions (`ENV-01`).
2. **`CP-06` (`TC-009`):** Author `.github/workflows/compatibility.yml` (`[PROPOSED]`) and `tests/test_compatibility_matrix.py` (validating workflow YAML, `pyproject.toml` version bounds, `os.linesep`-independent LF output, and cross-platform `tempfile.TemporaryDirectory` wheel installation).
3. **Post-Push CI Evidence:** Linux/macOS baseline cells transition from `[UNVERIFIED]` to `[REPO-VERIFIED]` **only after** GitHub Actions produces green run logs for `.github/workflows/compatibility.yml`.