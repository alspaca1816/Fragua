# Task Card: TC-006

## Metadata
* **Task ID:** `TC-006`
* **Title:** Typer Adapter (`CLIForge`) and Command Execution Wrapper
* **Priority:** P0 (Blocker)
* **Status:** Pending CP-1/CP-2 Approval
* **Dependencies:** `TC-003`, `TC-004`, `TC-005`
* **Related Requirements:** `FR-001`, `FR-002`, `FR-003B`, `FR-004`, `FR-005`, `FR-006`, `CMP-001`
* **Related ADRs:** `ADR-0001`, `ADR-0002`, `ADR-0003`, `ADR-0006`, `ADR-0007`

## 1. Objective
Implement `src/cliforge/adapters/typer.py` providing the canonical `CLIForge` class (and convenience function `adapt_typer`) to wrap an existing `typer.Typer` application without rewriting commands or replacing Typer's argument parser, supporting dual-position global options (`--output`, `--yes`), structured output contracts, `stderr` errors, confirmations, and legacy command backward compatibility.

## 2. Context
Per `FR-001`, `H-1`, and `H-2`, an existing `typer.Typer` app must adopt `CLIForge` with minimal changes:
* Existing `@app.command()` definitions remain untouched (`human_only` under `--output auto`, failing before execution with `ExitCode.UNSUPPORTED_OUTPUT = 6` if `--output json` is explicitly passed; preserving prior `stdout` bytes if a legacy command writes to `stdout` before failing).
* `@forge.command(output_model=..., confirmation=...)` attaches `OutputContract` and/or `ConfirmationSpec` to commands while delegating all CLI parsing, type conversion, and `--help` generation to Typer.
* Global `--output` (`auto|human|json`) and `--yes` options are injected at **both** the root callback level and each leaf command so callers can place them before or after subcommands, with leaf values overriding root values (`H-2`).

## 3. Target Areas
* Create `CLIForge/src/cliforge/adapters/typer.py`
* Update `CLIForge/src/cliforge/__init__.py` (re-export `CLIForge` and `adapt_typer` **lazily** via a PEP 562 module-level `__getattr__`; do **not** add a top-level import of `cliforge.adapters.typer` or `typer`, preserving the `import cliforge` sys.modules guarantee tested by `TC-001` / `AC-PKG-03`)
* Update `CLIForge/src/cliforge/__init__.py` (export `CLIForge`, `adapt_typer`)
* Create `CLIForge/tests/test_typer_adapter.py` and `CLIForge/tests/test_legacy_compat.py`

## 4. Constraints
* Use canonical public name `CLIForge` (and `adapt_typer`); do **not** name the class `CLIForgeTyper` (`L-1`).
* Do **not** import private `typer._click` internals or external `click`; use public Typer APIs (`typer.Typer`, `typer.main.get_command`, `typer.Exit`, `typer.Abort`, `typer.BadParameter`) (`C-1`).
* Do **not** implement custom CLI argument parsing or replace Typer's parameter validation.
* Do **not** monkey-patch `sys.stdout` or `builtins.print`.
* Raise a clear `CLIForgeConfigurationError` if a root or leaf command already defines conflicting option names matching `config.output_option_name` or `config.yes_option_name`.

## 5. Acceptance Criteria
1. Wrapping an existing `typer.Typer` instance with `forge = CLIForge(app, name=..., version=...)` preserves all existing commands, nested sub-typers (`app.add_typer`), arguments, options, defaults, callbacks, and `--help` output.
2. Global `--output` and `--yes` options work both **before** subcommands (`app --output json --yes cmd`) and **after** subcommands (`app cmd --output json --yes`), with leaf values overriding root values.
3. Commands registered with `output_model=MyModel` validate return values, write `cliforge.result.v1` JSON to `streams.stdout` in JSON mode, and render human output in Human mode.
4. Legacy commands without `output_model` execute normally under `--output auto`, fail before execution with `ExitCode.UNSUPPORTED_OUTPUT` (`6`) on `stderr` when `--output json` is passed, and preserve prior `stdout` bytes if they write to `stdout` before raising an exception (`H-1`).
5. Typer usage and parameter validation errors map to `ErrorEnvelope` (`USAGE_ERROR` / `VALIDATION_ERROR`, `exit_code=2`) on `stderr` with `0` bytes on `stdout`, occurring **before** confirmation prompts.
6. Confirmation-required commands enforce `enforce_confirmation(...)` prior to invoking the host callback.
7. Non-reserved host `typer.Exit(code=42)` preserves exit code `42`, and reserved collision `typer.Exit(code=4)` remaps to `1` with `details={"host_exit_code": 4, "remapped_from_reserved": true}`.
8. `src/cliforge/__init__.py` re-exports adapter symbols lazily (PEP 562): a bare `import cliforge` in a fresh subprocess leaves `typer` and `click` absent from `sys.modules`, while `from cliforge import CLIForge, adapt_typer` succeeds and resolves to the `cliforge.adapters.typer` objects.

## 6. Tests
* `tests/test_typer_adapter.py`:
  * Pre-existing multi-command + nested sub-group `typer.Typer` app adopted via `CLIForge(app)`.
  * `--help` verification on root and subcommands.
  * Dual-position `--output` and `--yes` (root-only, leaf-only, and leaf-overrides-root precedence).
  * Stream-injected execution across TTY and piped modes, confirmation accept/reject/missing-TTY, invalid argument failing with `2` before confirmation prompt, custom `typer.Exit(code=42)`, and reserved collision `typer.Exit(code=4)`.
* `tests/test_legacy_compat.py`:
  * Legacy `typer.echo()` command under `--output auto` vs. `--output json` (`exit_code=6`).
  * Legacy command writing `"partial output\n"` to `stdout` before raising `RuntimeError("boom")` (`stdout` retains `"partial output\n"`, `stderr` receives `cliforge.error.v1` JSON, exit code `10`).
* Execution commands:
  ```bash
  cd CLIForge
  uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy --strict src tests && uv run pytest tests/test_typer_adapter.py tests/test_legacy_compat.py