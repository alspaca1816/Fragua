# Task Card: TC-007

## Metadata
* **Task ID:** `TC-007`
* **Title:** Non-Executing Command Discovery Engine (`cliforge.discovery.v1`)
* **Priority:** P0 (Blocker)
* **Status:** Pending CP-1/CP-2 Approval
* **Dependencies:** `TC-003`, `TC-005`, `TC-006`
* **Related Requirements:** `FR-007`, `SEC-001`, `NFR-001`, `NFR-002`
* **Related ADRs:** `ADR-0001`, `ADR-0008`

## 1. Objective
Implement `src/cliforge/discovery.py` and wire `--cliforge-discover` (in both root and leaf positions) into `CLIForge` so automated consumers can inspect an application's command hierarchy, sorted `global_options`, parameter schemas, confirmation flags, and Pydantic v2 JSON Schemas deterministically without executing any command callbacks.

## 2. Context
Per `docs/CLI_PROTOCOL.md` Section 4 and `ADR-0008`, discovery inspects the command tree obtained from `typer.main.get_command(app)` via structural duck-typing (`CommandLike`, `ParameterLike`, `ChoiceTypeLike`) without importing `typer` or standalone `click`. `commands[]` are sorted lexicographically by `path`, `global_options[]` are sorted lexicographically by `name`, `hidden=True` commands are excluded by default, `output_model.model_json_schema()` is exported for contract-enabled commands, and `envvar`-backed or sensitive parameter defaults are redacted.

## 3. Target Areas
* Create `CLIForge/src/cliforge/discovery.py`
* Update `CLIForge/src/cliforge/adapters/typer.py` (wire eager `--cliforge-discover` in root and leaf positions writing `cliforge.discovery.v1` JSON to `streams.stdout` and exiting `0` regardless of `--output`)
* Update `CLIForge/src/cliforge/__init__.py` (export `discover_commands`, `DiscoveryDocument`)
* Create `CLIForge/tests/test_discovery.py`

## 4. Constraints
* `src/cliforge/discovery.py` must **not** import `typer` or `click` at module top level (`C-1` / `ADR-0001`).
* Discovery must **never** invoke any command callback or eager user callback.
* Passing `--cliforge-discover` together with `--output human` must still emit canonical `cliforge.discovery.v1` JSON (`L-2`).
* Redact parameter defaults whenever `param.envvar` is non-empty, parameter name matches sensitive substrings (`password`, `token`, `secret`, `key`, `auth`, `credential`), or default is a sentinel/callable (`default=None`, `has_default=True`, `default_redacted=True`).
* Exclude CLIForge's injected global options (`--output`, `--yes`, `--cliforge-discover`) from per-command `parameters[]` and list them once sorted by `name` in top-level `global_options[]`.

## 5. Acceptance Criteria
1. `discover_commands(app, name=..., version=...)` and `--cliforge-discover` produce exact `cliforge.discovery.v1` JSON matching Golden Fixture 3 in `docs/CLI_PROTOCOL.md` (including `global_options[]` sorted by `name`: `cliforge_discover`, `output`, `yes`).
2. Nested command groups produce space-separated paths (e.g., `"users create"`) sorted lexicographically.
3. Choice options populate `"type": "choice"` and `"choices": [...]`.
4. Hidden commands (`hidden=True`) are omitted unless `include_hidden=True` is explicitly passed.
5. Parameters with `envvar="DB_PASSWORD"` or `name="api_token"` never expose their default values in discovery output.
6. Side-effect spy attached to all command callbacks confirms `0` invocations during discovery, even when `--cliforge-discover --output human` is passed.

## 6. Tests
* `tests/test_discovery.py`:
  * Golden Fixture 3 byte-for-byte match (`svc-ctl` discovery document).
  * Nested subcommand hierarchy, choices, required vs. optional flags, hidden command filtering, `envvar` default redaction, `--cliforge-discover --output human` JSON verification, and callback side-effect spy (`call_count == 0`).
  * Determinism test verifying 50 repeated runs emit identical bytes.
* Execution commands:
  ```bash
  cd CLIForge
  uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy --strict src tests && uv run pytest tests/test_discovery.py