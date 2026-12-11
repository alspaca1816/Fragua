# Task Card: TC-006

## 1. Identification
* **Task ID:** `TC-006`
* **Title:** Typer Adapter (`CLIForge`) and Centralized Public API Export Assembly
* **Priority:** P0 (Blocker)
* **Target Checkpoint:** `CP-04` (Protocol Integration)
* **Status:** `BLOCKED BY PREDECESSOR (PENDING CP-02 APPROVAL)` *(Requires `CP-02` owner approval and both `TC-003` and `TC-005` completion)*

## 2. Purpose
* **Objective:** Implement `src/cliforge/adapters/typer.py` providing `CLIForge` and `adapt_typer` to wrap existing `typer.Typer` applications without rewriting commands or replacing Typer's parser, supporting global `--output` & `--yes`, output contracts, `stderr` errors, confirmations, and legacy backward compatibility, and serve as the centralized public export assembler for `src/cliforge/__init__.py` (`F-08`).
* **Requirements Covered:** `FR-001`, `FR-002`, `FR-003A`, `FR-003B`, `FR-004`, `FR-005`, `FR-006`, `CMP-001`, `NFR-001`
* **Related ADRs / Decisions:** `ADR-0001` (`Accepted`), `ADR-0002` (`Accepted`), `ADR-0003` (`Accepted`), `ADR-0006` (`Accepted`), `ADR-0007` (`Accepted`), `OD-02` Option A (`[OWNER-RATIFIED]` — dual-position global options with leaf precedence), `OD-03` Option A (`[OWNER-RATIFIED]` — supported public Typer APIs; no standalone/private Click access)

## 3. Target Areas & File Ownership (`F-08` & `F-12` Deduplicated)
* **Target Areas (Create / Modify):**
  * `CLIForge/src/cliforge/adapters/typer.py` (create)
  * `CLIForge/src/cliforge/adapters/__init__.py` (update with `CLIForge`, `adapt_typer`, `CLIForgeConfigurationError`)
  * `CLIForge/src/cliforge/__init__.py` (single centralized update assembling all core exports from `core`, `output`, `errors`, `exit_codes`, `confirmation` plus PEP 562 lazy exports for `CLIForge`, `adapt_typer`, `CLIForgeConfigurationError`)
  * `CLIForge/tests/test_typer_adapter.py` (create)
  * `CLIForge/tests/test_legacy_compat.py` (create)

## 4. Dependencies
* **Predecessor Task Cards:** `TC-003` and `TC-005` (Mandatory; transitively includes `TC-001`, `TC-002`, `TC-004`).

## 5. Acceptance Criteria
1. **Given** an existing `typer.Typer` app with nested `add_typer` groups and commands, **When** wrapped with `CLIForge(app)`, **Then** all existing commands and `--help` outputs work unmodified (`AC-TYPER-01`, `AC-TYPER-04`).
2. **Given** `--output` and `--yes` before or after subcommands (`OD-02` Option A `[OWNER-RATIFIED]`), **When** invoked, **Then** both positions work and leaf values override root values (`AC-TYPER-02`).
3. **Given** an invalid CLI argument on a confirmation-gated command, **When** invoked, **Then** it fails with `exit_code=2` before prompting (`AC-CONF-05`).
4. **Given** a legacy `@app.command()` without `output_model`, **When** run under `--output auto`, **Then** it runs normally; under `--output json`, it exits `6` with `0` bytes on `stdout`; if it prints `"partial\n"` and then raises `RuntimeError`, `"partial\n"` stays on `stdout` while `stderr` gets `ErrorEnvelope` (`AC-OUT-07`, `AC-TYPER-03`, `AC-ERR-06`).
5. **Given** `typer.Exit(code=42)` vs. `typer.Exit(code=4)`, **When** raised, **Then** `42` exits `42` and `4` remaps to `1` (`AC-ERR-05`, `AC-TYPER-05`).
6. **Given** `import cliforge` vs. `from cliforge import CLIForge`, **Then** bare `import cliforge` loads neither `typer` nor `click` (`PEP 562` lazy export), while `from cliforge import CLIForge` resolves `CLIForge` cleanly (`F-08`).

## 6. Validation Commands (Phase 1 — `F-10`)
```bash
cd CLIForge
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest tests/test_typer_adapter.py tests/test_legacy_compat.py
```
