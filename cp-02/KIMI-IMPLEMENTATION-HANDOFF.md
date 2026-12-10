# Kimi K3.1 Pro — CLIForge v0.1 Implementation Handoff Guide

* **Target Builder:** Kimi K3.1 Pro (OpenCode Agent / LLMTR NVIDIA Provider)
* **Prerequisite Gate:** **DO NOT START IMPLEMENTATION** until the project owner explicitly confirms `CP-02` approval (`OD-01`–`OD-04` ratified and `ADR-0001`–`ADR-0010` marked `Accepted`).

---

## 1. Mission and Architectural Boundaries
You are implementing **CLIForge (`cliforge` `v0.1.0`)**, a standalone Python library that adds deterministic JSON output contracts, per-stream TTY negotiation, structured `stderr` error envelopes, stable numeric exit codes, pre-side-effect confirmation gating, and non-executing command discovery to existing **Typer (`>=0.29.2,<1.0.0`)** CLI applications.

### Non-Negotiable Architectural Prohibitions
1. **No Custom CLI Parser:** Never write argument/option tokenizers or duplicate Typer's parameter validation.
2. **No Global Monkey-Patching:** Never overwrite `sys.stdout`, `sys.stderr`, `sys.stdin`, or `builtins.print`. Always pass `StreamSet`.
3. **Core Independence & Vendored Click Rule:** `cliforge.core`, `cliforge.output`, `cliforge.errors`, `cliforge.exit_codes`, `cliforge.confirmation`, and `cliforge.discovery` must **never** import `typer` or standalone `click` at top level. Use structural duck-typing protocols (`typing.Protocol`) in `errors.py` and `discovery.py`. Do **not** import private `typer._click` internals anywhere.
4. **No Plugin Registry:** Do not create dynamic entry-point loaders or abstract factory frameworks.
5. **No Backlog Scope:** Do not implement `BL-001`–`BL-006` from `CLIForge/backlog.md`.
6. **No PyPI Publishing:** Do not upload or reserve packages on PyPI (`OD-04`).

---

## 2. Authoritative Specification Map
Read these documents in order before writing code:
1. `CLIForge/AGENTS.md` — Permanent coding, stream, security, and quality gate rules.
2. `CLIForge/docs/ARCHITECTURE.md` — Component responsibilities, 8-state TTY matrix, and flow diagrams.
3. `CLIForge/docs/CLI_PROTOCOL.md` — Exact wire JSON schemas (`cliforge.result.v1`, `cliforge.error.v1`, `cliforge.discovery.v1`), authoritative `ErrorCode` table, and 5 golden fixtures.
4. `CLIForge/docs/COMPATIBILITY.md` — Python `>=3.11`, Pydantic `>=2.5.3,<3.0.0`, Typer `>=0.29.2,<1.0.0`, and OS support matrix.
5. `CLIForge/adr/ADR-0001` through `ADR-0010` — Approved architectural decisions.
6. `CLIForge/docs/TESTING.md` — 15 validation areas and clean-venv packaging test procedure.
7. `CLIForge/task-cards/TC-001` through `TC-009` — Individual Task Cards.

---

## 3. Mandatory Execution Sequence and Checkpoints

Execute strictly in batch order:
* **Batch 1 (`CP-03` Gate):** `TC-001` (Complete live `CP-0` runtime version check + package foundation + `build`/`twine` smoke check). **Stop and report `CP-03` evidence before Batch 2.**
* **Batch 2:** `TC-002` (`src/cliforge/core.py` — `StreamSet`, 8-state TTY resolution, `ExecutionConfig`).
* **Batch 3:** `TC-004` (`src/cliforge/exit_codes.py` & `src/cliforge/errors.py` — `ExitCode`, wire `ErrorCode`, `ErrorEnvelope`, `SecretRedactor`, duck-typed exception mapping + reserved collision remapping).
* **Batch 4 (Parallelizable — Disjoint Files):**
  * `TC-003` (`src/cliforge/output.py` — `OutputContract`, Pydantic validation, atomic canonical JSON, `HumanRenderer`, `BrokenPipeError` guard).
  * `TC-005` (`src/cliforge/confirmation.py` — `ConfirmationSpec`, `--yes` semantics, `stderr`/`stdin` prompts).
* **Batch 5:** `TC-006` (`src/cliforge/adapters/typer.py` — `CLIForge` / `adapt_typer`, dual-position `--output` & `--yes`, legacy `human_only` pass-through).
* **Batch 6 (`CP-04` Gate):** `TC-007` (`src/cliforge/discovery.py` — non-executing `cliforge.discovery.v1` + `--cliforge-discover`). **Verify all 5 golden fixtures at `CP-04`.**
* **Batch 7 (`CP-05` Gate):** `TC-008` (`src/cliforge/testing.py`, golden fixtures, Hypothesis property tests, real `subprocess` tests). **Verify all 45 acceptance criteria in `ACCEPTANCE_CRITERIA.md`.**
* **Batch 8 (`CP-06` Gate):** `TC-009` (`examples/task_runner_cli.py`, `README.md`, `sdist` + `wheel` build, `twine check`, and clean-venv wheel installation outside `CLIForge/`).

---

## 4. Authoritative Quality Gate Commands (Must Pass on Every Card)
```bash
cd CLIForge
uv run ruff check src tests examples
uv run ruff format --check src tests examples
uv run mypy --strict src tests examples
uv run pytest --cov=cliforge --cov-report=term-missing