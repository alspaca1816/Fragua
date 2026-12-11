# Task Card: TC-007

## 1. Identification
* **Task ID:** `TC-007`
* **Title:** Non-Executing Command Discovery Engine (`cliforge.discovery.v1`)
* **Priority:** P0 (Blocker)
* **Target Checkpoint:** `CP-04` (Protocol Integration Exit Gate)
* **Status:** `BLOCKED BY PREDECESSOR (PENDING CP-02 APPROVAL)` *(Requires `CP-02` owner approval and `TC-006` completion)*

## 2. Purpose
* **Objective:** Implement `src/cliforge/discovery.py`, wire eager `--cliforge-discover` into `CLIForge`, and perform the serialized discovery export update in `src/cliforge/__init__.py` (`discover_commands`, `DiscoveryDocument`, `CommandDescriptor`, `ParameterDescriptor`) so agents can inspect command hierarchies, sorted `global_options`, parameter metadata, confirmation flags, and Pydantic JSON Schemas deterministically without executing callbacks.
* **Requirements Covered:** `FR-007`, `SEC-001`, `NFR-001` (`AC-PKG-03b` `discovery.py` import check), `NFR-002`
* **Related ADRs / Decisions:** `ADR-0001` (`Accepted`), `ADR-0008` (`Accepted`), `OD-02` Option A (`[OWNER-RATIFIED]` — dual-position discovery flag), `OD-03` Option A (`[OWNER-RATIFIED]` — public Typer APIs and structural duck-typing)

## 3. Target Areas & File Ownership (`F-08`)
* **Target Areas (Create / Modify):**
  * `CLIForge/src/cliforge/discovery.py` (create)
  * `CLIForge/src/cliforge/adapters/typer.py` (serialized update: eager `--cliforge-discover` flag wiring)
  * `CLIForge/src/cliforge/__init__.py` (serialized update: append discovery exports after `TC-006`)
  * `CLIForge/tests/test_discovery.py` (create)

## 4. Dependencies
* **Predecessor Task Cards:** `TC-006` (Mandatory).

## 5. Acceptance Criteria
1. **Given** the `svc-ctl` reference CLI, **When** `discover_commands` or `svc-ctl --cliforge-discover` runs, **Then** output matches `tests/fixtures/discovery_svc_ctl.golden.json` byte-for-byte with `exit_code=0` (`AC-DISC-01`, `AC-DISC-02`).
2. **Given** `--cliforge-discover --output human`, **When** executed, **Then** canonical `cliforge.discovery.v1` JSON is still emitted to `stdout` (`AC-DISC-01`).
3. **Given** `hidden=True` commands and `envvar="DB_PASSWORD"` / `name="api_token"` parameters, **When** discovered, **Then** hidden commands are excluded and secret defaults report `default: null, default_redacted: true` (`AC-DISC-03`, `AC-DISC-04`).
4. **Given** callback invocation counters across 50 discovery runs, **When** checked, **Then** `0` callbacks executed and all 50 outputs are byte-for-byte identical (`AC-DISC-01`, `AC-DISC-05`).
5. **Given** `import cliforge.discovery` in a clean subprocess, **When** `sys.modules` is inspected, **Then** neither `typer` nor `click` is loaded (`AC-PKG-03b`).

## 6. Validation Commands (Phase 1 — `F-10`)
```bash
cd CLIForge
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest tests/test_discovery.py
```
