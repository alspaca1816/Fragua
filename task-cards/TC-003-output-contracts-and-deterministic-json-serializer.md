# Task Card: TC-003

## Metadata
* **Task ID:** `TC-003`
* **Title:** Output Contracts and Deterministic JSON / Human Serialization
* **Priority:** P0 (Blocker)
* **Status:** Ready
* **Dependencies:** `TC-002`
* **Related Requirements:** `FR-003A`, `FR-003B`, `NFR-001`, `NFR-002`
* **Related ADRs:** `ADR-0001`, `ADR-0002`

## 1. Objective
Implement `src/cliforge/output.py` to define `OutputContract`, validate command return values against Pydantic v2 `BaseModel` schemas, emit deterministic `cliforge.result.v1` JSON to `stdout`, and render human-readable output when `ResolvedFormat.HUMAN` is active.

## 2. Context
Per `docs/CLI_PROTOCOL.md` Section 2 and `ADR-0002`, commands opting into structured output declare a Pydantic v2 `BaseModel`. Return values are validated via `model.model_validate(...)`, dumped via `model_dump(mode="json")`, wrapped in `{"command": ..., "data": ..., "kind": "result", "ok": true, "protocol_version": "1.0"}`, and serialized with `sort_keys=True`, `ensure_ascii=False`, `separators=(",", ":")`, `allow_nan=False`, and a trailing `\n`.

## 3. Target Areas
* Create `CLIForge/src/cliforge/output.py`
* Update `CLIForge/src/cliforge/__init__.py` (export `OutputContract`, `render_command_output`, `serialize_result_envelope`)
* Create `CLIForge/tests/test_output_contracts.py`

## 4. Constraints
* `src/cliforge/output.py` must **not** import `typer` or `click`.
* Never write partial output to `streams.stdout` if validation or JSON serialization fails; raise `OutputValidationError` or `OutputSerializationError` (defined in `output.py` or `errors.py`—coordinate clean exception inheritance) before writing to `stdout`.
* Never include timestamps, random IDs, or ANSI escape codes in JSON output.
* Strip ANSI escape codes from default `HumanRenderer` output when `config.no_color` is `True` or `is_stream_tty(streams.stdout)` is `False`.

## 5. Acceptance Criteria
1. `OutputContract(model=MyModel, human_renderer=None)` validates both `MyModel` instances and raw `dict` values compatible with `MyModel`.
2. `serialize_result_envelope(command="deploy", payload=result, contract=contract)` produces exact `cliforge.result.v1` JSON matching Golden Fixture 1 in `docs/CLI_PROTOCOL.md`.
3. `Decimal`, `datetime`, `UUID`, `Enum`, `None` optional fields, and nested `BaseModel` objects serialize deterministically with sorted keys.
4. Invalid return values raise `OutputValidationError` carrying structured Pydantic error locations/messages, and `float("nan")` raises `OutputSerializationError`.
5. `render_command_output(...)` writes canonical JSON + `\n` to `streams.stdout` under `ResolvedFormat.JSON` and invokes custom `human_renderer` (or default key-value `HumanRenderer`) under `ResolvedFormat.HUMAN`.

## 6. Tests
* `tests/test_output_contracts.py`:
  * Golden Fixture 1 byte-for-byte match (`deploy` result).
  * Nested models, `Decimal("12.34")`, UTC `datetime`, `UUID`, `Enum`, and `Optional[str] = None`.
  * Determinism check (100 iterations yield identical bytes).
  * Invalid model data and `NaN` value leave `streams.stdout.getvalue() == ""` and raise typed output errors.
  * `ResolvedFormat.HUMAN` default rendering and custom `human_renderer` rendering.
* Execution commands:
  ```bash
  cd CLIForge
  uv run ruff check src tests && uv run mypy --strict src tests && uv run pytest tests/test_output_contracts.py