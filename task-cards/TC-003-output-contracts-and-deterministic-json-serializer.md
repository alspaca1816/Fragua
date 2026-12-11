# Task Card: TC-003

## 1. Identification
* **Task ID:** `TC-003`
* **Title:** Output Contracts and Deterministic JSON / Human Serialization
* **Priority:** P0 (Blocker)
* **Target Checkpoint:** `CP-04` (Protocol Integration)
* **Status:** `BLOCKED BY PREDECESSOR (PENDING CP-02 APPROVAL)` *(Requires `CP-02` owner approval and `TC-002` completion)*

## 2. Purpose
* **Objective:** Implement `src/cliforge/output.py` providing `OutputContract`, Pydantic v2 return-value validation, atomic canonical `cliforge.result.v1` JSON serialization, `HumanRenderer` rendering, ASCII ESC escaping (`\u001b`), and clean `BrokenPipeError` handling.
* **Requirements Covered:** `FR-003A`, `FR-003B`, `NFR-001` (`AC-PKG-03b` `output.py` import check), `NFR-002`
* **Related ADRs / Decisions:** `ADR-0001` (`Accepted`), `ADR-0002` (`Accepted`)

## 3. Target Areas & File Ownership (`F-08`)
* **Target Areas (Create):**
  * `CLIForge/src/cliforge/output.py`
  * `CLIForge/tests/test_output_contracts.py`
* **Prohibited Modifications:** **Do NOT modify `src/cliforge/__init__.py`** (public export assembly is centralized in `TC-006` so Batch 3 `TC-003` || `TC-004` stays 100% file-disjoint per `F-08`).

## 4. Dependencies
* **Predecessor Task Cards:** `TC-002` (Mandatory — `StreamSet`, `ResolvedFormat`, `ExecutionConfig`).
* **Parallelization Note:** Executes concurrently with `TC-004` in Batch 3 with zero shared files.

## 5. Acceptance Criteria
1. **Given** `DeployResult(service="billing-api", replicas=3, status="deployed")`, **When** serialized, **Then** output matches `tests/fixtures/result_deploy.golden.json` byte-for-byte with trailing LF `\n` (`AC-OUT-01`).
2. **Given** identical model inputs serialized 100 times, **When** compared, **Then** all 100 byte sequences are identical (`AC-OUT-02`).
3. **Given** `Decimal`, UTC `datetime`, `UUID`, `Enum`, `None`, nested `BaseModel`, and `"\x1b[31mred\x1b[0m"`, **When** serialized to JSON, **Then** all serialize cleanly and ESC bytes appear as `\u001b` (`AC-OUT-03`, `AC-OUT-04`).
4. **Given** invalid return data or `float("nan")`, **When** `render_command_output` runs, **Then** `0` bytes write to `streams.stdout` and `OutputValidationError` or `OutputSerializationError` (`exit_code=5`) is raised (`AC-OUT-05`).
5. **Given** `ResolvedFormat.HUMAN`, `BrokenPipeError` on `stdout`, or `import cliforge.output` in a clean subprocess, **Then** human text renders cleanly, `BrokenPipeError` is suppressed, and neither `typer` nor `click` is imported (`AC-OUT-06`, `AC-PKG-03b`).

## 6. Validation Commands (Phase 1 — `F-10`)
```bash
cd CLIForge
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest tests/test_output_contracts.py
```
