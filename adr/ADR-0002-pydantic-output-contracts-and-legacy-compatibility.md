# ADR-0002: Pydantic Output Contracts and Legacy Command Compatibility

* **Status:** Proposed
* **Date:** 2026-12-08

## Context
Existing Typer commands frequently print free-form text via `typer.echo()` or `print()`, whereas automated consumers require deterministic, schema-validated JSON (`FR-003`).

## Problem
Attempting to auto-convert arbitrary `print()` output from legacy commands into JSON via global `sys.stdout` capture produces brittle strings, breaks human terminal output, and violates the no-monkey-patching constraint.

## Decision
1. **Explicit Pydantic v2 Output Contracts:** Commands opt into structured machine output by declaring `output_model: type[BaseModel]` (wrapped in `OutputContract`) and returning either an instance of `output_model` or a `dict` validated via `output_model.model_validate(...)`.
2. **Atomic Deterministic Serialization:** Validated models serialize in memory inside the `cliforge.result.v1` envelope (`sort_keys=True`, `ensure_ascii=False`, `separators=(",", ":")`, `allow_nan=False`, single LF `\n`) before writing to `stdout`.
3. **Human Mode Rendering:** Under `ResolvedFormat.HUMAN`, contract-enabled commands render via an optional `human_renderer` callback or CLIForge's default key-value `HumanRenderer`.
4. **Legacy Command Policy (`human_only` & `H-1` Stream Rule):** Commands without an `OutputContract` execute completely unmodified under `--output auto` (both TTY and non-TTY). Because CLIForge does not buffer or intercept legacy `stdout`, if a legacy command writes to `stdout` and subsequently fails at runtime, prior `stdout` bytes remain intact while CLIForge emits the structured `ErrorEnvelope` (or human error text) to `stderr`. If a caller explicitly passes `--output json` to a legacy command, CLIForge fails before callback execution with `UNSUPPORTED_OUTPUT_FORMAT` (`ExitCode.UNSUPPORTED_OUTPUT = 6`) on `stderr` and `0` bytes on `stdout`.

## Alternatives Considered
* **Alternative A (Global `stdout` capture and JSON wrapping of raw strings):** Wrap `print()` output in `{"text": "..."}`.
* **Alternative B (Require all commands in an adapted app to declare a Pydantic model immediately):** Reject unmigrated commands at startup.

## Reasons for Rejecting Alternatives
* **Alternative A** violates Section 5 ("Do not introduce broad stdout interception or monkey-patching").
* **Alternative B** prevents incremental adoption on existing Typer apps (`FR-001`).

## Consequences
* Incremental migration is frictionless while maintaining honest, enforceable stream guarantees (`H-1`).

## Risks
* A command declaring `output_model` might still call `print()` directly inside its body. Documented as a contract violation and tested in conformance helpers.

## Implementation Implications
* Implemented in `TC-003` (`src/cliforge/output.py`) and `TC-006` (`src/cliforge/adapters/typer.py`).

## References
* `docs/CLI_PROTOCOL.md` Sections 2 & 3
* `docs/REQUIREMENTS.md` (`FR-003A`, `FR-003B`, `FR-004`)