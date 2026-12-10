# ADR-0006: Stable Exit-Code Registry and Host Interoperability

* **Status:** Proposed
* **Date:** 2026-12-08

## Context
Automation runners rely on process exit codes to classify failures (`FR-005`). Host Typer applications may also raise `typer.Exit(code=N)` with custom numeric codes, some of which may collide with CLIForge's reserved exit codes (`M-2`).

## Problem
Leaving collisions between host `typer.Exit(code=N)` codes and CLIForge's semantic exit codes undefined causes ambiguous automation behavior (e.g., mistaking a generic domain failure exiting `4` for `CONFIRMATION_REQUIRED`).

## Decision
Define `ExitCode(IntEnum)` in `src/cliforge/exit_codes.py`:
* `0`: `SUCCESS`
* `1`: `COMMAND_ERROR`
* `2`: `USAGE_ERROR` (aligned with Typer/Click syntax and parameter validation errors)
* `3`: `USER_CANCELLED`
* `4`: `CONFIRMATION_REQUIRED`
* `5`: `OUTPUT_ERROR`
* `6`: `UNSUPPORTED_OUTPUT`
* `10`: `INTERNAL_ERROR`
* `130`: `INTERRUPTED` (`SIGINT`)

### Deterministic Host `typer.Exit(code=N)` Resolution Table (`M-2`)

| Host `typer.Exit(code=N)` Value | Process Exit Code | Wire `error.code` | `error.details` | Rationale |
|---|---|---|---|---|
| `N == 0` | `0` (`SUCCESS`) | *(None — success)* | *(None)* | Normal clean exit. |
| `N == 1` | `1` (`COMMAND_ERROR`) | `"COMMAND_ERROR"` | `{}` | Standard generic failure. |
| `N in {2, 3, 4, 5, 6, 10, 130}` *(Reserved Collision)* | `1` (`COMMAND_ERROR`) | `"COMMAND_ERROR"` | `{"host_exit_code": N, "remapped_from_reserved": true}` | Prevents host domain exits from spoofing CLIForge protocol semantics while preserving original code in structured `details`. |
| `N` any other non-zero integer (`7..9`, `11..129`, `131..255`) | `N` *(Preserved)* | `"COMMAND_ERROR"` | `{"host_exit_code": N}` | Preserves non-colliding host custom exit codes verbatim. |

## Alternatives Considered
* **Alternative A (Pass colliding host exit codes `4`, `5`, `6` through unchanged):** Allow a host command raising `typer.Exit(code=4)` to masquerade as `CONFIRMATION_REQUIRED`.
* **Alternative B (Overwrite all non-zero host exit codes with `1`):** Destroy all custom host exit codes.

## Reasons for Rejecting Alternatives
* **Alternative A** corrupts CLIForge's semantic exit-code contract for automated callers.
* **Alternative B** breaks host applications that rely on custom non-colliding exit codes (e.g., `42`).

## Consequences
* Every possible integer exit code raised by a host command resolves deterministically without ambiguity.

## Risks
* Host scripts checking for raw exit codes `2`–`6` raised explicitly via `typer.Exit` must inspect `error.details.host_exit_code` or use non-reserved codes. Documented in `CLI_PROTOCOL.md`.

## Implementation Implications
* Implemented in `TC-004` (`src/cliforge/exit_codes.py`, `src/cliforge/errors.py`) and verified in `TC-006`.

## References
* `docs/CLI_PROTOCOL.md` Section 3
* `docs/REQUIREMENTS.md` (`FR-005`)