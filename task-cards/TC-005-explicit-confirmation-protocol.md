# Task Card: TC-005

## Metadata
* **Task ID:** `TC-005`
* **Title:** Explicit Confirmation Protocol and `--yes` Enforcement
* **Priority:** P0 (Blocker)
* **Status:** Ready
* **Dependencies:** `TC-002`, `TC-004`
* **Related Requirements:** `FR-006`, `NFR-001`
* **Related ADRs:** `ADR-0001`, `ADR-0007`

## 1. Objective
Implement `src/cliforge/confirmation.py` providing `ConfirmationSpec` and `enforce_confirmation(...)` so designated operations require explicit user confirmation interactively (via `stderr`/`stdin`) or `--yes` non-interactively before any side effects occur.

## 2. Context
Per `ADR-0007` and `docs/ARCHITECTURE.md` Section 6, confirmation gating must occur after CLI argument parsing/validation and strictly before executing the host command callback. Prompts must write to `streams.stderr` so piped `streams.stdout` remains valid JSON when `stdin` is a TTY (`mycli deploy | jq .`).

## 3. Target Areas
* Create `CLIForge/src/cliforge/confirmation.py`
* Update `CLIForge/src/cliforge/__init__.py` (export `ConfirmationSpec`, `enforce_confirmation`)
* Create `CLIForge/tests/test_confirmation.py`

## 4. Constraints
* `src/cliforge/confirmation.py` must **not** import `typer` or `click`.
* Never write confirmation prompts to `streams.stdout`.
* Never block reading `streams.stdin` when `is_stream_tty(streams.stdin)` is `False`.
* Do not build an authorization or permission system.

## 5. Acceptance Criteria
1. `ConfirmationSpec(prompt: str | None = None, required: bool = True)` resolves default prompt `"Confirm execution of '<command>'?"` when `prompt` is `None`.
2. When `spec is None` or `spec.required is False`, `enforce_confirmation(...)` returns immediately regardless of `yes` or `stdin` TTY state.
3. When `spec.required is True` and `yes is True`, `enforce_confirmation(...)` returns immediately without reading `streams.stdin`.
4. When `spec.required is True`, `yes is False`, and `is_stream_tty(streams.stdin)` is `True`:
   * Writes `<prompt> [y/N]: ` to `streams.stderr` (zero bytes to `streams.stdout`).
   * Reads one line from `streams.stdin`; accepts `"y"` or `"yes"` (case-insensitive, whitespace-stripped); raises `UserCancelledError` (`ExitCode.USER_CANCELLED = 3`) on `"n"`, `""`, EOF, or any other input.
5. When `spec.required is True`, `yes is False`, and `is_stream_tty(streams.stdin)` is `False`:
   * Raises `ConfirmationRequiredError` (`ExitCode.CONFIRMATION_REQUIRED = 4`) matching Golden Fixture 2A in `docs/CLI_PROTOCOL.md`.

## 6. Tests
* `tests/test_confirmation.py`:
  * Interactive TTY `"y"`, `"YES\n"`, `"n"`, `""`, and EOF (`""` from closed buffer) behaviors.
  * Piped `stdout` (`isatty=False`) + interactive `stdin` (`isatty=True`) verifies `stdout` stays empty while prompt goes to `stderr`.
  * Non-TTY `stdin` without `--yes` raises `ConfirmationRequiredError` matching Golden Fixture 2A.
  * Non-TTY `stdin` with `--yes` succeeds without touching `stdin` or `stderr`.
  * Undesignated command with/without `--yes` succeeds with zero side effects.
* Execution commands:
  ```bash
  cd CLIForge
  uv run ruff check src tests && uv run mypy --strict src tests && uv run pytest tests/test_confirmation.py