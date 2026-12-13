# Kimi K3.1 Pro — CLIForge v0.1 Implementation Handoff Specification (`D8` — Reconciled)

* **Target Builder:** Kimi K3.1 Pro (OpenCode / LLMTR NVIDIA Provider)
* **Owner Authorization (`[OWNER-APPROVED]`, 2026-12-13):** The project owner approved `CP-02` closure and explicitly authorized `CP-03`, beginning with `TC-001`.
* **Documentation Landing Verified (`[OWNER-CONFIRMED]`, 2026-12-13):** The approved `CP-02` documentation baseline and closure record were committed, pushed, and verified against remote `main` at `1317243ebe7899174a714a7b507ac69b317433fd`; the project owner recorded that local/remote verification on 2026-12-13. This prerequisite is satisfied, and `TC-001` is authorized to receive its approved implementation prompt. Implementation has not started.
* **Completed Decision Prerequisites (`[OWNER-RATIFIED]`):**
  1. Owner Decisions `OD-01` through `OD-04` were ratified as Option A on 2026-12-11 and are binding `v0.1` engineering constraints.
  2. `adr/ADR-0001-core-and-adapter-boundaries.md` through `adr/ADR-0010-development-and-quality-toolchain.md` carry status **`Accepted`**.
  3. OD and ADR ratification remains binding and unchanged; this approval neither reopens nor replaces those decisions.
* **Authorization Scope:** Authorization to start `CP-03` / `TC-001` does not authorize automatic execution of all subsequent Task Cards; each remains subject to its documented predecessor and checkpoint gates.
* **Binding Baseline:** The existing architecture, accepted ADRs, ratified Owner Decisions, requirements, protocol, Task Cards, and quality gates remain binding.

---

## 1. Mission & Non-Negotiable Architectural Rules
You are implementing **CLIForge (`cliforge` `v0.1.0`)**, a standalone Python library (`requires-python = ">=3.11"`) that wraps existing **Typer (`>=0.29.2,<1.0.0`)** CLI applications with:
1. **Per-stream TTY negotiation** (`StreamSet`: independent `stdin`, `stdout`, `stderr` TTY checks; `--output auto|human|json`).
2. **Pydantic v2 (`>=2.5.3,<3.0.0`) output contracts** emitting atomic, byte-for-byte deterministic `cliforge.result.v1` UTF-8 JSON (`sort_keys=True`, `separators=(",", ":")`, `allow_nan=False`, single trailing LF `\n`, ASCII ESC `0x1b` escaped as `\u001b`, clean `BrokenPipeError` handling).
3. **Legacy command backward compatibility** (`human_only` commands run unmodified under `--output auto`, and fail before execution with `ExitCode.UNSUPPORTED_OUTPUT = 6` under `--output json`).
4. **Structured `stderr` error envelopes (`cliforge.error.v1`)** with `0` bytes on `stdout` for all CLIForge-controlled failures, secret redaction (`SecretRedactor`), default traceback suppression (`debug=False`), and deterministic `ExitCode` registry (`0, 1, 2, 3, 4, 5, 6, 10, 130`) remapping colliding host `typer.Exit(code=R)` codes (`R in {2,3,4,5,6,10,130}`) to `1`.
5. **Pre-side-effect confirmation gating (`ConfirmationSpec`)** evaluated after Typer parameter validation (`exit_code=2`), prompting via `stderr`/`stdin` in interactive sessions, bypassing via `--yes`, and failing with `ExitCode.CONFIRMATION_REQUIRED = 4` in non-interactive runs without `--yes`.
6. **Non-executing command discovery (`cliforge.discovery.v1` via `--cliforge-discover`)** emitting deterministic sorted JSON command trees, `global_options`, parameter metadata, redacted secret defaults, and Pydantic v2 JSON Schemas with `0` callback runs.

### Mandatory Prohibitions
* **No Custom CLI Parser:** Delegate all CLI parsing and `--help` output to Typer.
* **No Global Monkey-Patching:** Never overwrite `sys.stdout`, `sys.stderr`, `sys.stdin`, or `builtins.print`.
* **Core Independence & Lazy PEP 562 Exports (`NFR-001`):** Core modules (`core`, `output`, `errors`, `exit_codes`, `confirmation`, `discovery`) must never import `typer` or standalone `click` at top level, and `src/cliforge/__init__.py` must use module-level `__getattr__` for adapter exports so `import cliforge` never eagerly loads `typer` or `click`. Never import private `typer._click` internals (`OD-03`).
* **Serialized `src/cliforge/__init__.py` Ownership (`F-08`):** `TC-002`, `TC-003`, `TC-004`, and `TC-005` must **never** modify `src/cliforge/__init__.py`. Centralized export assembly occurs in `TC-006`, followed by serialized additions in `TC-007` and `TC-008`.
* **No Backlog or PyPI Actions:** Do not implement `BL-001`–`BL-006` (`backlog.md`) or publish/reserve packages on PyPI (`OD-04`).

---

## 2. Authoritative Repository Reading Order
Read these repository files in order before executing `TC-001`. All paths are relative to the repository root:
1. `AGENTS.md` — Coding, stream, security, and phase-aware quality-gate rules.
2. `docs/ARCHITECTURE.md` — System architecture, 8-state TTY matrix, and component boundaries (`[APPROVED]`).
3. `docs/CLI_PROTOCOL.md` — Normative wire JSON schemas (`cliforge.result.v1`, `cliforge.error.v1`, `cliforge.discovery.v1`), `ErrorCode`-to-`ExitCode` table, and 5 golden fixtures (`[APPROVED]`).
4. `docs/COMPATIBILITY.md` — Declared compatibility, intended CI matrix (`[PROPOSED]`), and `[UNVERIFIED]` execution status.
5. `docs/ACCEPTANCE_CRITERIA.md` — All `45` acceptance criteria (`AC-PKG-03` staged across `CP-03`–`CP-05`).
6. `adr/ADR-0001-core-and-adapter-boundaries.md` through `adr/ADR-0010-development-and-quality-toolchain.md` — Architectural decision records (status **`Accepted`**; this prerequisite is complete).
7. `cp-02/RISK-AND-DECISION-REGISTER.md` (`D7`) — Ratified outcomes for `OD-01`–`OD-04` and `ENV-01` prerequisite.
8. `docs/REQUIREMENTS.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/TESTING.md`, and `task-cards/TC-001` through `TC-009`.

---

## 3. Eight-Batch Execution Sequence (`9` Tasks, `9` Direct Edges, `34` Transitive Pairs)

| Batch | Task Card(s) | Scope & Exclusive / Serialized Ownership | Checkpoint Gate & Mandatory Stop Rule |
|---|---|---|---|
| **Batch 1** | `TC-001` | Live `ENV-01` check, `pyproject.toml`, `README.md` (stub), `src/cliforge/` skeleton + PEP 562 `__init__.py`, `test_package_foundation.py` (`AC-PKG-03a`), `test_typer_smoke.py` | **STOP AT `CP-03`:** Report live `ENV-01` versions, Phase 1 quality gates (`src tests`), `test_typer_smoke.py`, and `build` + `twine check` before Batch 2. |
| **Batch 2** | `TC-002` | `src/cliforge/core.py`, `tests/test_core_streams.py` (`AC-PKG-03b` core check; **do not touch `__init__.py`**) | Advance to Batch 3 after green Phase 1 gates. |
| **Batch 3** | `TC-003` \|\| `TC-004` | Parallel disjoint work (**neither edits `__init__.py`**): `TC-003` (`output.py`, `test_output_contracts.py`) & `TC-004` (`exit_codes.py`, `errors.py`, `test_errors_and_exits.py`) | Advance to Batch 4 after both pass Phase 1 gates & Golden Fixtures 1, 2A–2C. |
| **Batch 4** | `TC-005` | `src/cliforge/confirmation.py`, `tests/test_confirmation.py` (**do not touch `__init__.py`**) | Advance to Batch 5 after green Phase 1 gates. |
| **Batch 5** | `TC-006` | `src/cliforge/adapters/typer.py`, centralized public export assembly in `src/cliforge/__init__.py` (`F-08`), `test_typer_adapter.py`, `test_legacy_compat.py` | Advance to Batch 6 after green Phase 1 gates. |
| **Batch 6** | `TC-007` | `src/cliforge/discovery.py`, `--cliforge-discover` in `adapters/typer.py`, serialized discovery exports in `src/cliforge/__init__.py`, `test_discovery.py` (Fixture 3) | **STOP AT `CP-04`:** Report protocol integration & all 5 golden fixture results before Batch 7. |
| **Batch 7** | `TC-008` | `src/cliforge/testing.py`, serialized testing exports in `src/cliforge/__init__.py`, `test_conformance.py`, `test_determinism_properties.py`, `test_subprocess.py`, `test_architecture_boundaries.py` (`AC-PKG-03c`), `test_docs_consistency.py` | **STOP AT `CP-05`:** Report MVP acceptance (`45` ACs, full 6-module boundary suite, docs consistency, `0` P0/P1 defects) before Batch 8. |
| **Batch 8** | `TC-009` | `examples/task_runner_cli.py`, final `README.md`, `.github/workflows/compatibility.yml` (`[PROPOSED]`), `test_example_integration.py`, `test_compatibility_matrix.py`, `build`/`twine`, cross-platform `tempfile.TemporaryDirectory` clean-venv check | **STOP AT `CP-06`:** Report final distribution & compatibility matrix readiness evidence. |

---

## 4. Phase-Aware Quality-Gate Commands (`F-10`)
* **Phase 1 (`CP-03`–`CP-05` / `TC-001`–`TC-008`, before `examples/` exists):**
  ```bash
  uv run ruff check src tests
  uv run ruff format --check src tests
  uv run mypy --strict src tests
  uv run pytest --cov=cliforge --cov-report=term-missing
  ```
* **Phase 2 (`CP-06` / `TC-009`, after `examples/task_runner_cli.py` is created):**
  ```bash
  uv run ruff check src tests examples
  uv run ruff format --check src tests examples
  uv run mypy --strict src tests examples
  uv run pytest --cov=cliforge --cov-report=term-missing
  ```
