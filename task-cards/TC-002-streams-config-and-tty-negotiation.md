# Task Card: TC-002

## Metadata
* **Task ID:** `TC-002`
* **Title:** Streams, Execution Configuration, and Per-Stream TTY Negotiation
* **Priority:** P0 (Blocker)
* **Status:** Ready
* **Dependencies:** `TC-001`
* **Related Requirements:** `FR-002`, `NFR-001`
* **Related ADRs:** `ADR-0001`, `ADR-0004`

## 1. Objective
Implement `src/cliforge/core.py` providing injectable `StreamSet` I/O streams, safe per-stream TTY inspection, `OutputMode` (`auto`, `human`, `json`), `ResolvedFormat` (`human`, `json`), `ExecutionConfig`, and independent resolution of output format vs. interactive confirmation capability.

## 2. Context
Per `ADR-0004` and `docs/ARCHITECTURE.md` Section 4, CLIForge must never collapse `stdin`, `stdout`, and `stderr` into one global TTY boolean. Output formatting depends strictly on `OutputMode` and `streams.stdout`, whereas interactive confirmation prompting depends strictly on `--yes` and `streams.stdin`.

## 3. Target Areas
* Create `CLIForge/src/cliforge/core.py`
* Update `CLIForge/src/cliforge/__init__.py` (export `StreamSet`, `OutputMode`, `ResolvedFormat`, `ExecutionConfig`, `is_stream_tty`)
* Create `CLIForge/tests/test_core_streams.py`

## 4. Constraints
* `src/cliforge/core.py` must **not** import `typer` or `click`.
* Never call `sys.stdout.isatty()` directly inside resolution functions; always inspect the passed `StreamSet`.
* `is_stream_tty(stream)` must safely return `False` if `stream` lacks `.isatty()` or raises `AttributeError`, `ValueError`, or `OSError`.
* Do not implement Pydantic serialization (`TC-003`) or error envelopes (`TC-004`) in `core.py`.

## 5. Acceptance Criteria
1. `StreamSet.default()` wraps `sys.stdin`, `sys.stdout`, and `sys.stderr`; `StreamSet(stdin=..., stdout=..., stderr=...)` accepts custom `TextIO` or mock stream objects.
2. `OutputMode` is a `StrEnum` with values `"auto"`, `"human"`, `"json"`.
3. `ResolvedFormat` is a `StrEnum` with values `"human"`, `"json"`.
4. `resolve_output_format(mode: OutputMode, streams: StreamSet) -> ResolvedFormat` satisfies all 8 combinations of `(stdin_tty, stdout_tty, stderr_tty)` and explicit mode overrides (`AC-CORE-02`..`AC-CORE-04`).
5. `can_prompt_interactively(yes: bool, streams: StreamSet) -> bool` returns `False` when `yes=True`, `True` when `yes=False` and `is_stream_tty(streams.stdin)` is `True`, and `False` when `yes=False` and `is_stream_tty(streams.stdin)` is `False`.
6. `ExecutionConfig` is an immutable/validated dataclass or Pydantic config holding `output_mode: OutputMode = OutputMode.AUTO`, `yes: bool = False`, `debug: bool = False`, `no_color: bool = False`, and configurable global option names (`output_option_name`, `yes_option_name`, `discover_option_name`).

## 6. Tests
* `tests/test_core_streams.py`:
  * Exhaustive parameterized test covering all 8 `(stdin_tty, stdout_tty, stderr_tty)` states under `OutputMode.AUTO`, `OutputMode.HUMAN`, and `OutputMode.JSON`.
  * Closed `io.StringIO` and custom stream objects without `.isatty()` method.
  * Subprocess boundary check confirming `import cliforge.core` does not import `typer`.
* Execution commands:
  ```bash
  cd CLIForge
  uv run ruff check src tests && uv run mypy --strict src tests && uv run pytest tests/test_core_streams.py