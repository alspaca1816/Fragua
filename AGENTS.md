# AGENTS.md — CLIForge Engineering & Agent Governance Rules

## 1. Project Identity & Scope
* **Project:** `CLIForge` (`cliforge` `v0.1.0`), a Python library adding deterministic JSON output contracts, stream-aware TTY negotiation, structured `stderr` error envelopes, stable numeric exit codes, pre-side-effect confirmation gating, and non-executing command discovery to existing **Typer** CLI applications.
* **Repository Path Convention:** The repository root is the CLIForge project root. All project paths are relative to that root, and repository validation commands run from that root unless explicitly documented otherwise.
* **Authoritative Specification Hierarchy:**
  1. Explicit owner decisions `OD-01`–`OD-04`, each ratified as Option A (`[OWNER-RATIFIED]`), and approved checkpoints (`CP-0`..`CP-6`).
  2. `docs/ARCHITECTURE.md`, `docs/CLI_PROTOCOL.md`, `docs/ACCEPTANCE_CRITERIA.md`, `docs/COMPATIBILITY.md`.
  3. `adr/ADR-0001-core-and-adapter-boundaries.md` through `ADR-0010-development-and-quality-toolchain.md` (status `Accepted`).
  4. `docs/REQUIREMENTS.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/TESTING.md`, and `task-cards/TC-001` through `TC-009`.
* **Binding Owner-Ratified Engineering Constraints (Option A, 2026-12-11):**
  * **`OD-01` Platform Policy:** Linux (`ubuntu-latest`) and macOS (`macos-latest`) on Python `3.11`–`3.13` are Tier-1 blocking CI targets; Windows is Tier-2 best-effort in `v0.1`. Policy ratification is not CI execution evidence.
  * **`OD-02` Global Option Placement:** `--output`, `--yes`, and `--cliforge-discover` are mandatory at root and leaf positions, with leaf-overrides-root precedence.
  * **`OD-03` Adapter Boundary:** Use supported public Typer APIs in `cliforge.adapters.typer` and structural `typing.Protocol` duck-typing in applicable core modules. Never add a standalone `click` dependency or import private `typer._click` internals.
  * **`OD-04` Distribution Restriction:** Do not reserve `cliforge` on PyPI or publish artifacts before explicit post-`CP-06` owner authorization.

## 2. Hard Architectural Prohibitions
1. **No Custom CLI Parser:** Never build a custom argument/option tokenizer or duplicate Typer's CLI parsing or `--help` generation.
2. **No Global Stream Monkey-Patching:** Never overwrite `sys.stdout`, `sys.stderr`, `sys.stdin`, or `builtins.print`. Pass `StreamSet` explicitly.
3. **Core / Adapter Boundary (`NFR-001`; `OD-03` `[OWNER-RATIFIED]`):** Core modules (`cliforge.core`, `cliforge.output`, `cliforge.errors`, `cliforge.exit_codes`, `cliforge.confirmation`, `cliforge.discovery`) must **never** import `typer` or standalone `click` at top level. Use structural `typing.Protocol` duck-typing and never import private `typer._click` internals.
4. **Lazy Public Exports (`PEP 562`):** `src/cliforge/__init__.py` must use module-level `__getattr__` for adapter exports so `import cliforge` never eagerly loads `typer` or `click`.
5. **Single-Owner / Serialized `__init__.py` Policy (`F-08`):** `TC-002`–`TC-005` must **not** modify `src/cliforge/__init__.py`. Centralized export assembly belongs to `TC-006`, with serialized additions in `TC-007` and `TC-008`.
6. **Scope Discipline (`OD-04` `[OWNER-RATIFIED]`):** Do not implement `BL-001`–`BL-006` from `backlog.md`, add a plugin system, or publish/reserve anything on PyPI.

## 3. Stream, Protocol & Security Rules
* **Stream Separation:** CLIForge-controlled failures and contract-enabled commands must write `0` bytes to `stdout` and emit structured `cliforge.error.v1` JSON to `stderr`. Legacy `human_only` commands preserve prior `stdout` output if failing mid-execution.
* **Determinism (`NFR-002`):** Serialize JSON deterministically (`sort_keys=True`, `ensure_ascii=False`, `separators=(",", ":")`, `allow_nan=False`, single trailing LF `\n`), escaping ASCII ESC (`0x1b`) as `\u001b`, with zero random IDs or timestamps.
* **Security (`SEC-001`):** Scrub environment secrets and Bearer/Basic tokens via `SecretRedactor`, suppress stack traces unless `debug=True`, and redact `envvar`-backed or sensitive defaults during discovery.

## 4. Phase-Aware Quality Gates (`F-10`)
Quality-gate commands must target only directories that exist at the active checkpoint:

* **Phase 1 — Checkpoints `CP-03`, `CP-04`, and `CP-05` (`TC-001` through `TC-008`, before `examples/` exists):**
  ```bash
  uv run ruff check src tests
  uv run ruff format --check src tests
  uv run mypy --strict src tests
  uv run pytest --cov=cliforge --cov-report=term-missing
  ```

* **Phase 2 — Checkpoint `CP-06` (`TC-009`, once `examples/task_runner_cli.py` is created):**
  ```bash
  uv run ruff check src tests examples
  uv run ruff format --check src tests examples
  uv run mypy --strict src tests examples
  uv run pytest --cov=cliforge --cov-report=term-missing
  ```

## 5. Checkpoint Authorization Rule
* `CP-02` closure and `CP-03` (`TC-001`) are owner-approved (`[OWNER-APPROVED]`, 2026-12-13). The documentation landing condition is satisfied at commit `1317243ebe7899174a714a7b507ac69b317433fd` (project-owner verification, 2026-12-13). Inspect the actual current branch and repository state before executing any Task Card. Authorization to execute `TC-001` does not authorize automatic execution of later Task Cards; each remains subject to its documented predecessor and checkpoint gates.
* Pause at `CP-03` (`TC-001`), `CP-04` (`TC-007`), `CP-05` (`TC-008`), and `CP-06` (`TC-009`) to report verifiable evidence before advancing.
