# CP-02 Risk and Decision Register (`D7` — Reconciled)

* **Checkpoint:** `CP-02`
* **Date:** 2026-12-10
* **Last Updated:** 2026-12-13
* **Purpose:** Authoritative register of owner-ratified decisions (`OD-01`–`OD-04`), unverified technical evidence (`ENV-01`–`ENV-02`), reconciled specification discrepancies (`OBS-01`–`OBS-03`), and technical implementation risks (`RSK-01`–`RSK-04`).
* **Governance Rule:** `OD-01`–`OD-04` have been ratified by the project owner. `ADR-0001`–`ADR-0010` have also been ratified and accepted. These decisions constitute binding v0.1 constraints. Changes require explicit owner authorization.

---

## 1. Owner Decisions (`[OWNER-CONFIRMED]` — Authority: Project Owner Only)

**Ratification Authority:** Project Owner
**Ratification Date:** 2026-12-11
**Ratification Record:** The project owner has reviewed and explicitly
selected Option A for OD-01, OD-02, OD-03, and OD-04.
All four decisions are ratified and constitute binding v0.1
implementation constraints.

| Decision ID | Subject | Evidence & Classification | Affected Reqs, ADRs & Tasks | Options, Rationale & Consequences | Required Owner Action | Status |
|---|---|---|---|---|---|---|
| **`OD-01`** | **Operating-System Support Tiers in `v0.1`** | `[OWNER-CONFIRMED]` (`docs/COMPATIBILITY.md`, `F-06`) | `CMP-001`, `FR-008`; `ADR-0003`; `TC-008`, `TC-009`, `.github/workflows/compatibility.yml` | **Selected Option A (OWNER-RATIFIED):** Linux (`ubuntu-latest`) and macOS (`macos-latest`) across Python `3.11`–`3.13` are Tier-1 blocking CI targets in `v0.1`. Windows is Tier-2 best-effort compatibility in `v0.1`. Any future promotion of Windows support to Tier 1 is subject to a separate owner decision.<br>**Option B (NOT SELECTED):** Add `windows-latest` to the blocking CI matrix in `.github/workflows/compatibility.yml` (`TC-009`). | None — ratified by project owner on 2026-12-11. | **RATIFIED - OPTION A** |
| **`OD-02`** | **Dual-Position Global Options (`--output`, `--yes`, `--cliforge-discover`)** | `[OWNER-CONFIRMED]` (`docs/ARCHITECTURE.md` §4, `F-09`) | `FR-001`, `FR-006`, `FR-007`; `TC-006`, `TC-007` | **Selected Option A (OWNER-RATIFIED):** Register global CLIForge flags at both root (`app [OPTS] cmd`) and leaf (`app cmd [OPTS]`) command levels, with leaf-level values overriding root-level values when both are supplied. This supports natural flag placement for human operators and agent callers.<br>**Option B (NOT SELECTED):** Restrict global options to root-level placement only (`app [OPTS] cmd`). | None — ratified by project owner on 2026-12-11. | **RATIFIED - OPTION A** |
| **`OD-03`** | **Typer Vendored Click Access Strategy** | `[OWNER-CONFIRMED]` (`ADR-0001`, `ADR-0003`, `F-09`) | `NFR-001`, `CMP-001`, `FR-004`, `FR-007`; `ADR-0001`, `ADR-0003`; `TC-001`, `TC-004`, `TC-006`, `TC-007` | **Selected Option A (OWNER-RATIFIED):** Use supported public Typer APIs (`typer.main.get_command`, `typer.Exit`, `typer.Abort`, `typer.BadParameter`) inside `cliforge.adapters.typer`, and structural `typing.Protocol` duck-typing in `errors.py` and `discovery.py`. Do not introduce a standalone Click dependency or import private `typer._click` internals.<br>**Option B (NOT SELECTED):** Add an explicit standalone Click dependency or use private `typer._click` imports, increasing framework coupling and violating the intended core/adapter boundary. | None — ratified by project owner on 2026-12-11. | **RATIFIED - OPTION A** |
| **`OD-04`** | **PyPI Name Reservation & Publishing Restriction (`cliforge`)** | `[OWNER-CONFIRMED]` (`ADR-0009`, `F-09`) | `PKG-001`; `ADR-0009`; `TC-001`, `TC-009` | **Selected Option A (OWNER-RATIFIED):** Restrict `v0.1` distribution activities to local `sdist` and wheel builds, `twine check`, and isolated `tempfile.TemporaryDirectory` installation verification. Do not reserve the `cliforge` name on PyPI or upload distribution artifacts before explicit owner authorization after `CP-06`.<br>**Option B (NOT SELECTED):** Authorize reserving `cliforge` on PyPI before `CP-06`. | None — ratified by project owner on 2026-12-11. | **RATIFIED - OPTION A** |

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
| **`OBS-03`** | The project owner had manually changed `adr/ADR-0001`–`ADR-0010` to `Proposed`, while earlier dependent documentation described them as approved architectural decisions. | `[OWNER-CONFIRMED]` | The project owner subsequently ratified ADR-0001 through ADR-0010 on 2026-12-11. Their statuses were changed from `Proposed` to `Accepted`. Dependent documents must consistently reflect their ratified status. |

---

## 4. Technical Implementation Risks (`[DERIVED]`)

| Risk ID | Risk Description | Severity | Affected Tasks | Mitigation |
|---|---|---|---|---|
| **`RSK-01`** | Host developer calls `print()` directly inside an `output_model`-enabled command, contaminating `stdout` JSON. | Medium | `TC-006`, `TC-008`, `TC-009` | Document clearly in `AGENTS.md`, `README.md`, and `examples/task_runner_cli.py`; enforce via `assert_json_result`. |
| **`RSK-02`** | Legacy host command raises `typer.Exit(code=R)` where `R in {2, 3, 4, 5, 6, 10, 130}`, colliding with reserved CLIForge exit codes. | Medium | `TC-004`, `TC-006` | Remap colliding host codes deterministically to `ExitCode.COMMAND_ERROR` (`1`) with `details={"host_exit_code": R, "remapped_from_reserved": True}` (`ADR-0006` `Accepted`). |
| **`RSK-03`** | Host Typer command already defines `--output`, `--yes`, or `--cliforge-discover`. | Low | `TC-002`, `TC-006` | Configurable option names on `ExecutionConfig`; raise `CLIForgeConfigurationError` at `CLIForge(app)` wrap time on conflict. |
| **`RSK-04`** | Upstream Typer release changes internal command structure. | Low | `TC-001`, `TC-006`, `TC-009` | Pin `typer>=0.29.2,<1.0.0` in `pyproject.toml` and isolate all Typer inspection inside `cliforge.adapters.typer`. |

---

## 5. Deferred Documentation Follow-ups (Non-Normative)

**Deferred documentation follow-up — `R-003-A`:** Some ADRs contain bare `Section N` references whose relationship to the original project brief has not been independently established. The authoritative brief and a verifiable section mapping have not yet been located. No mapping is asserted or inferred. This clarification remains deferred and does not reopen or invalidate `ADR-0001` through `ADR-0010`, alter any ratified decision, or act as an active implementation blocker. The independent `CP-02` review identified no concrete `TC-001` implementation ambiguity arising from this issue. Revisit when the authoritative brief becomes available or when a specific implementation ambiguity makes the mapping necessary.
