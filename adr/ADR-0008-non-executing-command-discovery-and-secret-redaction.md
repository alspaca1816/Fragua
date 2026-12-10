# ADR-0008: Non-Executing Command Discovery and Secret Redaction

* **Status:** Proposed
* **Date:** 2026-12-08

## Context
LLM agents and orchestrators need to inspect an application's command tree, parameter constraints, confirmation flags, and Pydantic output schemas before invoking commands (`FR-007`), without relying on external `click` imports (`C-1`).

## Problem
Parsing `--help` output is lossy and ambiguous, whereas executing command callbacks during inspection could trigger side effects or leak environment variable defaults.

## Decision
1. Expose discovery both programmatically (`discover_commands(app)`) and via `--cliforge-discover` (accepted in root or leaf position, always emitting `cliforge.discovery.v1` JSON to `stdout` and exiting `0` regardless of `--output` mode).
2. Inspect the command tree returned by `typer.main.get_command(app)` via structural duck-typing (`CommandLike`, `ParameterLike`, `ChoiceTypeLike`) in deterministic sorted `path` order, sorting `global_options[]` lexicographically by `name`, and omitting `hidden=True` commands by default.
3. Export Pydantic v2 `output_model.model_json_schema()` for contract-enabled commands (`supports_json: true`) and set `output_contract: null, supports_json: false` for legacy commands.
4. Redact parameter defaults whenever `param.envvar` is set, the parameter name matches sensitive patterns (`password`, `token`, `secret`, `key`, `auth`, `credential`), or the default is non-JSON-serializable (`default: null, default_redacted: true`).

## Alternatives Considered
* **Alternative A (Generate discovery by parsing `--help` text):** Scrape help output.
* **Alternative B (Import `click` or `typer._click` directly for `isinstance` checks):** Couple discovery to Click classes.

## Reasons for Rejecting Alternatives
* **Alternative A** cannot expose Pydantic JSON Schemas or structured confirmation metadata.
* **Alternative B** breaks against Typer `0.29.x`'s vendored Click (`C-1`) and prevents core module independence (`NFR-001`).

## Consequences
* Deterministic, safe, framework-decoupled discovery output.

## Risks
* Custom parameter types without standard type names map to `"type": "unknown"` without failing discovery.

## Implementation Implications
* Implemented in `TC-007` (`src/cliforge/discovery.py`).

## References
* `docs/CLI_PROTOCOL.md` Section 4
* `docs/REQUIREMENTS.md` (`FR-007`, `SEC-001`)