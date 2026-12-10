# ADR-0007: Explicit Confirmation Protocol and `--yes` Semantics

* **Status:** Proposed
* **Date:** 2026-12-07

## Context
Mutating or destructive CLI operations must not execute silently in unattended agent/CI workflows, while read-only commands should not require `--yes` (`FR-006`).

## Problem
Ad-hoc `typer.confirm()` calls inside command bodies write prompts to `stdout` (corrupting JSON streams), hang when `stdin` is non-TTY, and are invisible to command discovery.

## Decision
1. Commands declare confirmation requirements declaratively via `ConfirmationSpec(prompt=..., required=True)` on `@forge.command(...)`.
2. CLIForge evaluates `ConfirmationPolicy` **after** Typer/Click parameter parsing/validation and **strictly before** invoking the command callback.
3. Behavior matrix:
   * `requires_confirmation == False`: command runs normally; `--yes` is an explicit no-op.
   * `requires_confirmation == True` and `--yes == True`: command proceeds without prompting.
   * `requires_confirmation == True`, `--yes == False`, `stdin.isatty() == True`: write `<prompt> [y/N]: ` to `streams.stderr` and read `streams.stdin`; accept only `"y"` or `"yes"` (case-insensitive), otherwise abort with `USER_CANCELLED` (`ExitCode.USER_CANCELLED = 3`).
   * `requires_confirmation == True`, `--yes == False`, `stdin.isatty() == False`: fail immediately with `CONFIRMATION_REQUIRED` (`ExitCode.CONFIRMATION_REQUIRED = 4`).

## Alternatives Considered
* **Alternative A (Monkey-patch `typer.confirm` and `click.confirm`):** Intercept Click's prompt helper globally.
* **Alternative B (Require `--yes` on all commands when `--output json` is active):** Gate every command in JSON mode.

## Reasons for Rejecting Alternatives
* **Alternative A** violates the no-monkey-patching principle and cannot expose `requires_confirmation` in static discovery (`FR-007`).
* **Alternative B** creates friction on safe read-only commands (`FR-006`: "Not every command should require confirmation").

## Consequences
* Prompts never pollute `stdout`, non-interactive callers never hang, and discovery exposes exact confirmation requirements upfront.

## Risks
* Host commands that call `typer.confirm()` directly inside legacy callbacks will still use Click's behavior unless migrated to `ConfirmationSpec`. Documented in migration guidance.

## Implementation Implications
* Implemented in `TC-005` (`src/cliforge/confirmation.py`) and integrated in `TC-006`.

## References
* `docs/ARCHITECTURE.md` Section 6
* `docs/REQUIREMENTS.md` (`FR-006`)