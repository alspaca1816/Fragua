# AGENTS.md — Permanent Engineering Instructions for CLIForge

## 1. Project Identity and Purpose
**CLIForge** (`cliforge`) is a standalone, installable Python library that adds a deterministic interoperability layer to existing CLI applications (starting with Typer) for human users, LLM agents, shell scripts, and CI/CD pipelines.

CLIForge **complements** Typer and Click; it **never** replaces their command parsers, parameter typing, argument conversion, or help generators.

## 2. Authoritative Documentation Reading Order
Before modifying or creating any file in `CLIForge/`, read in order:
1. `CLIForge/AGENTS.md` (this file — permanent rules)
2. `CLIForge/docs/ARCHITECTURE.md` (system boundaries and flows)
3. `CLIForge/docs/CLI_PROTOCOL.md` (authoritative JSON schemas, wire error codes, and golden fixtures)
4. `CLIForge/docs/COMPATIBILITY.md` (Python/Typer/Pydantic/OS matrix and vendored Click policy)
5. Relevant ADRs in `CLIForge/adr/`
6. The single assigned Task Card in `CLIForge/task-cards/TC-XXX-*.md`

## 3. Architectural Constraints (Non-Negotiable)
* **No Custom Parser:** Never implement custom CLI argument parsing, option tokenization, or input parameter validation. Delegate all CLI parsing to Typer.
* **No Global Monkey-Patching:** Never overwrite `sys.stdout`, `sys.stderr`, `sys.stdin`, or `builtins.print` globally. Always pass explicit `StreamSet` instances.
* **No Plugin Framework:** Do not introduce dynamic entry-point discovery, global registries, or abstract factory frameworks.
* **Core Independence & Vendored Click Rule:** Modules `cliforge.core`, `cliforge.output`, `cliforge.errors`, `cliforge.exit_codes`, `cliforge.confirmation`, and `cliforge.discovery` must **not** import `typer` or standalone `click` at module top level. Use structural duck-typing (`typing.Protocol`) in `errors.py` and `discovery.py`, and isolate public Typer API usage (`typer.main.get_command`, `typer.Exit`, `typer.Abort`, `typer.BadParameter`) inside `cliforge.adapters.typer`.
* **Backward Compatibility:** Legacy Typer commands without a declared `OutputContract` must execute normally under `--output auto` and fail fast with `ExitCode.UNSUPPORTED_OUTPUT` (`6`) under explicit `--output json`.

## 4. Coding and Naming Conventions
* **Layout:** `src/cliforge/` package layout with PEP 561 `py.typed` marker.
* **Python Target:** Python `>=3.11` with full type annotations (`mypy --strict` must pass).
* **Canonical Public Adapter Name:** Use `CLIForge` (and convenience function `adapt_typer`). Do not introduce `CLIForgeTyper`.
* **Naming:**
  * Modules/functions/variables: `snake_case`
  * Classes/Enums/Pydantic models: `PascalCase`
  * Constants/Error codes: `UPPER_SNAKE_CASE`
  * Private helpers: leading underscore `_helper_name`
* **Public API:** Explicitly declare `__all__` in `src/cliforge/__init__.py` and every public module.
* **Lazy Adapter Exports (PEP 562):** `src/cliforge/__init__.py` must never import `cliforge.adapters.typer`, `typer`, or `click` at module top level. Framework-independent core symbols may be re-exported eagerly; adapter symbols (`CLIForge`, `adapt_typer`) must be re-exported **lazily** via a module-level `__getattr__` (PEP 562) that imports `cliforge.adapters.typer` only on first attribute access, so a bare `import cliforge` never loads `typer` or `click` into `sys.modules`. Permanent regression guard: `tests/test_package_foundation.py` (`TC-001`).

## 5. Stream, Output, and Error Protocol Rules
* **Independent TTY Checks:** Never collapse `stdin`, `stdout`, and `stderr` into one boolean. Output format depends on `--output` and `stdout.isatty()`; interactive confirmation prompts depend on `--yes` and `stdin.isatty()`.
* **Strict Stream Separation:**
  * Machine-readable results (`cliforge.result.v1`) and discovery documents (`cliforge.discovery.v1`) write **only** to `stdout`.
  * Interactive confirmation prompts, diagnostic logs, and structured errors (`cliforge.error.v1`) write **only** to `stderr`.
  * For all CLIForge-controlled failures and contract-enabled commands, `stdout` must receive **0 bytes** on failure. (Legacy `human_only` commands own `stdout` directly; prior `stdout` writes before a legacy runtime failure remain intact while `stderr` receives the structured error).
* **Deterministic JSON:** Serialize in memory as one atomic string with `sort_keys=True`, `ensure_ascii=False`, `separators=(",", ":")`, `allow_nan=False`, and a single trailing `\n` (`0x0A`). Never include timestamps, random UUIDs, or raw ANSI escape bytes in JSON output.
* **Security & Privacy:** Never emit environment secrets, tokens, or stack traces by default (`debug=False`). Discovery must never execute command callbacks or expose `envvar`-backed or sensitive parameter defaults.

## 6. Builder Workflow and Scope Discipline
* Execute **one Task Card at a time** in strict dependency order (`TC-001` through `TC-009`).
* Do **not** implement items listed in `CLIForge/backlog.md`.
* Do **not** alter public schemas or exit codes without updating `docs/CLI_PROTOCOL.md` and the corresponding ADR.
* Never mark a Task Card complete without running the exact quality gate commands below and recording actual execution output.

## 7. Authoritative Quality Gate Commands
Run from `CLIForge/`:
```bash
# Create/sync dev environment
uv sync --dev

# Lint and format check (authoritative gate)
uv run ruff check src tests examples
uv run ruff format --check src tests examples

# Static type checking (authoritative gate)
uv run mypy --strict src tests examples

# Run test suite with coverage (authoritative gate)
uv run pytest --cov=cliforge --cov-report=term-missing

# Build sdist and wheel and validate metadata
uv run python -m build
uv run twine check dist/*