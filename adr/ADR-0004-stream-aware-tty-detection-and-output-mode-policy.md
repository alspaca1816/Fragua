# ADR-0004: Independent Stream TTY Detection and Output Mode Policy

* **Status:** Accepted
* **Date:** 2026-12-07

## Context
CLI processes frequently run with mixed stream attachments (e.g., `stdout` piped to `jq` while `stdin` and `stderr` remain connected to an interactive terminal, or `stdin` redirected from `/dev/null` while `stdout` is a TTY).

## Problem
Checking a single global `sys.stdout.isatty()` boolean either breaks interactive confirmation prompts when `stdout` is piped or hangs waiting for input on a non-TTY `stdin`.

## Decision
1. Encapsulate `stdin`, `stdout`, and `stderr` in an injectable `StreamSet` dataclass.
2. Evaluate `is_stream_tty(stream)` independently per stream (returning `False` safely if `.isatty()` is missing or raises `ValueError`/`OSError`).
3. Decouple **output format** from **confirmation interactivity**:
   * `--output auto` resolves to `ResolvedFormat.HUMAN` iff `is_stream_tty(streams.stdout)` is `True`, else `ResolvedFormat.JSON`.
   * Explicit `--output human` or `--output json` overrides automatic detection.
   * Confirmation prompts require `is_stream_tty(streams.stdin)` to be `True` (unless `--yes` is passed).

## Alternatives Considered
* **Alternative A (Single global `is_interactive` flag based on `stdout.isatty()`):** Treat piped `stdout` as completely non-interactive.
* **Alternative B (Environment-variable-only mode switch like `CLIFORGE_JSON=1`):** Omit `--output` flag.

## Reasons for Rejecting Alternatives
* **Alternative A** prevents interactive operators from confirming piped commands (`mycli deploy | jq .`).
* **Alternative B** is less explicit and discoverable for LLM agents than `--output auto|human|json`.

## Consequences
* All 8 combinations of `(stdin_tty, stdout_tty, stderr_tty)` behave deterministically and are 100% testable in memory via `StreamSet`.

## Risks
* None significant; standard `io.StringIO` and `pytest` `capsys` objects work out of the box with `StreamSet`.

## Implementation Implications
* Implemented in `TC-002` (`src/cliforge/core.py`).

## References
* `docs/ARCHITECTURE.md` Section 4
* `docs/REQUIREMENTS.md` (`FR-002`)