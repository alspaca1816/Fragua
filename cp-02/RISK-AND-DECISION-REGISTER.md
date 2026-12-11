# CP-02 Risk and Decision Register (`D7` — Reconciled)

* **Checkpoint:** `CP-02`
* **Date:** 2026-12-10
* **Purpose:** Authoritative register of pending Owner Decisions (`OD-01`–`OD-04`), unverified technical evidence (`ENV-01`), reconciled specification discrepancies (`OBS-01`–`OBS-03`), and technical implementation risks (`RSK-01`–`RSK-04`).
* **Governance Rule:** No `[PROPOSED]` decision or ADR (`adr/ADR-0001`–`ADR-0010`, currently `Proposed` `[OWNER-CONFIRMED]`) is ratified in this document. Only the project owner may ratify pending decisions.

---

## 1. Pending Owner Decisions (`[PROPOSED]` — Authority: Project Owner Only)

| Decision ID | Subject | Evidence & Classification | Affected Reqs, ADRs & Tasks | Options, Rationale & Consequences | Required Owner Action | Status |
|---|---|---|---|---|---|---|
| **`OD-01`** | **Operating-System Support Tiers in `v0.1`** | `[PROPOSED]` (`docs/COMPATIBILITY.md`, `F-06`) | `CMP-001`, `FR-008`; `ADR-0003`; `TC-008`, `TC-009`, `.github/workflows/compatibility.yml` | **Option A (Recommended):** Designate Linux (`ubuntu-latest`) and macOS (`macos-latest`) across Python `3.11`–`3.13` as Tier-1 blocking CI targets in `v0.1`, and Windows as Tier-2 best-effort compatibility (pure-Python UTF-8/LF handling, cross-platform `tempfile.TemporaryDirectory` verification), promoting Windows to Tier-1 in `v0.2`.<br>**Option B:** Add `windows-latest` to the blocking CI matrix in `.github/workflows/compatibility.yml` (`TC-009`). | Ratify Option A or Option B at `CP-02` exit. | **Open — Owner Decision Required** |
| **`OD-02`** | **Dual-Position Global Options (`--output`, `--yes`, `--cliforge-discover`)** | `[PROPOSED]` (`docs/ARCHITECTURE.md` §4, `F-09`) | `FR-001`, `FR-006`, `FR-007`; `TC-006`, `TC-007` | **Option A (Recommended):** Register global CLIForge flags at both root (`app [OPTS] cmd`) and leaf (`app cmd [OPTS]`) command levels with leaf-overrides-root precedence so both human operators and agent callers can pass flags naturally.<br>**Option B:** Restrict global options to root-level placement only (`app [OPTS] cmd`). | Ratify Option A or Option B at `CP-02` exit. | **Open — Owner Decision Required** |
| **`OD-03`** | **Typer Vendored Click Access Strategy** | `[PROPOSED]` (`ADR-0001`, `ADR-0003`, `F-09`) | `NFR-001`, `CMP-001`, `FR-004`, `FR-007`; `ADR-0001`, `ADR-0003`; `TC-001`, `TC-004`, `TC-006`, `TC-007` | **Option A (Recommended):** Use public Typer APIs (`typer.main.get_command`, `typer.Exit`, `typer.Abort`, `typer.BadParameter`) in `cliforge.adapters.typer` and structural `typing.Protocol` duck-typing in `errors.py` and `discovery.py`, avoiding standalone `click` and private `typer._click` imports.<br>**Option B:** Add explicit `click` dependency or private `typer._click` imports (increases coupling and violates `NFR-001`). | Ratify Option A or Option B at `CP-02` exit. | **Open — Owner Decision Required** |
| **`OD-04`** | **PyPI Name Reservation & Publishing Restriction (`cliforge`)** | `[PROPOSED]` (`ADR-0009`, `F-09`) | `PKG-001`; `ADR-0009`; `TC-001`, `TC-009` | **Option A (Recommended):** Keep `v0.1` scoped strictly to local `sdist`/`wheel` build, `twine check`, and isolated `tempfile.TemporaryDirectory` installation; defer reserving `cliforge` on PyPI or uploading artifacts until explicit post-`CP-06` owner authorization.<br>**Option B:** Authorize reserving `cliforge` on PyPI prior to `CP-06`. | Ratify Option A or Option B at `CP-02` exit. | **Open — Owner Decision Required** |

---

## 2. Unverified Technical Evidence (`[UNVERIFIED]`)

| Evidence ID | Description | Classification | Affected Checkpoint & Tasks | Resolution Plan | Status |
|---|---|---|---|---|---|
| **`ENV-01`** | **Live Builder Python & Toolchain Versions:** Local Python patch version (`>=3.11`), `uv` availability, and resolved `typer` / `pydantic` wheel versions have not yet been inspected in a live runtime environment. | `[UNVERIFIED]` | `CP-03` (`TC-001` Step 1) | Mandatory Step 1 of `TC-001`: Kimi executes `python --version`, `uv --version`, and records exact resolved `typer` and `pydantic` versions in the `CP-03` evidence report before creating downstream modules. | **Scheduled in `TC-001`** |
| **`ENV-02`** | **CI Matrix Execution (`F-06`):** `.github/workflows/compatibility.yml` (`[PROPOSED]`) has not yet been created or run on GitHub Actions. | `[UNVERIFIED]` | `CP-06` (`TC-009`) | Created in `TC-009` (`CP-06`); Linux/macOS baseline support remains `[UNVERIFIED]` until GitHub Actions produces passing run logs. | **Scheduled in `TC-009`** |

---

## 3. Reconciled Specification & Governance Observations (`OBS-01`–`OBS-03`)

| ID | Discrepancy Summary | Classification | Resolution Applied in `CP-02` Closure |
|---|---|---|---|
| **`OBS-01`** | `cp-02/RISK-AND-DECISION-REGISTER.md` previously contained only its filename as placeholder text while `D1` cited `OD-01`–`OD-04` and `ENV-01`. | `[DERIVED]` | Replaced placeholder with this complete register (`D7`) synchronized with `D1`, `D2`, `D5`, `D6`, `D8`, and `TC-001`–`TC-009`. |
| **`OBS-02`** | `CP-02-READINESS-REPORT.md` previously reported `15` requirements and cited `DOC-001`, whereas `docs/REQUIREMENTS.md` defines `14` requirements and `DOC-001` lacked CP-1 provenance. | `[DERIVED]` | Removed unsubstantiated `DOC-001` (example/README coverage remains mapped under `PKG-001` / `AC-DIST-03`) and unified all counts to `14` requirements (`0` orphans). |
| **`OBS-03`** | Owner manually corrected `adr/ADR-0001`–`ADR-0010` to `Proposed`, while `D8` described them as approved architectural decisions. | `[OWNER-CONFIRMED]` | Preserved `adr/ADR-0001`–`ADR-0010` untouched and corrected `D8` and all dependent documents to treat ADRs as `[PROPOSED]` until owner ratification. |

---

## 4. Technical Implementation Risks (`[DERIVED]`)

| Risk ID | Risk Description | Severity | Affected Tasks | Mitigation |
|---|---|---|---|---|
| **`RSK-01`** | Host developer calls `print()` directly inside an `output_model`-enabled command, contaminating `stdout` JSON. | Medium | `TC-006`, `TC-008`, `TC-009` | Document clearly in `AGENTS.md`, `README.md`, and `examples/task_runner_cli.py`; enforce via `assert_json_result`. |
| **`RSK-02`** | Legacy host command raises `typer.Exit(code=R)` where `R in {2, 3, 4, 5, 6, 10, 130}`, colliding with reserved CLIForge exit codes. | Medium | `TC-004`, `TC-006` | Remap colliding host codes deterministically to `ExitCode.COMMAND_ERROR` (`1`) with `details={"host_exit_code": R, "remapped_from_reserved": True}` (`ADR-0006` `[PROPOSED]`). |
| **`RSK-03`** | Host Typer command already defines `--output`, `--yes`, or `--cliforge-discover`. | Low | `TC-002`, `TC-006` | Configurable option names on `ExecutionConfig`; raise `CLIForgeConfigurationError` at `CLIForge(app)` wrap time on conflict. |
| **`RSK-04`** | Upstream Typer release changes internal command structure. | Low | `TC-001`, `TC-006`, `TC-009` | Pin `typer>=0.29.2,<1.0.0` in `pyproject.toml` and isolate all Typer inspection inside `cliforge.adapters.typer`. |
