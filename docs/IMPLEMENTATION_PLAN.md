# CLIForge v0.1 Dependency and Execution Plan (`D4` — Reconciled)

## 1. Execution Governance & Checkpoint Stop Conditions
* **Pre-Implementation Gate (`DOCUMENTATION LANDING VERIFIED`):** `CP-02` closure and `CP-03` / `TC-001` are owner-approved (`[OWNER-APPROVED]`, 2026-12-13), and the documentation landing is verified at commit `1317243ebe7899174a714a7b507ac69b317433fd` (project-owner verification, 2026-12-13). The builder must inspect the actual current branch and repository state before execution. This authorization applies to `CP-03` / `TC-001` only; `CP-04`–`CP-06` remain subject to their documented predecessor and checkpoint requirements.
* **Binding Decision Baseline:** All task cards must implement `OD-01`–`OD-04` Option A: Linux/macOS Tier 1 with Windows Tier 2 in `v0.1`, root-and-leaf global options with leaf precedence, public Typer APIs plus structural `typing.Protocol` without standalone/private Click access, and no PyPI reservation or publication before explicit post-`CP-06` authorization.
* **Checkpoint Stop Gates:**
  1. **`CP-03` (After Batch 1 / `TC-001`):** Package builds, local install succeeds, public root import + PEP 562 lazy-export check passes (`AC-PKG-03a`), live Python version (`>=3.11`) recorded (`ENV-01`), basic Typer smoke fixture passes (`tests/test_typer_smoke.py`), and Phase 1 quality gates (`src tests`) exit `0`.
  2. **`CP-04` (After Batch 6 / `TC-007`):** Output contracts, automatic JSON, `stdout`/`stderr` separation, structured errors, exit codes, confirmations, discovery, per-module import checks (`AC-PKG-03b`), and golden fixtures pass.
  3. **`CP-05` (After Batch 7 / `TC-008`):** Existing Typer app integration, backward compatibility, conformance/Hypothesis/subprocess suites, full 6-module boundary suite (`AC-PKG-03c`), documentation consistency check, and `0` open critical/high defects verified.
  4. **`CP-06` (After Batch 8 / `TC-009`):** `sdist`/`wheel` build, `twine check`, cross-platform `tempfile.TemporaryDirectory` clean-venv installation, `examples/task_runner_cli.py`, final `README.md`, Phase 2 quality gates (`src tests examples`), and `.github/workflows/compatibility.yml` (`[PROPOSED]`) + `tests/test_compatibility_matrix.py` completed.

---

## 2. Preserved Directed Acyclic Graph (`DAG`)

```mermaid
flowchart LR
    TC001["TC-001<br/>Package Foundation<br/>[Batch 1 | CP-03]"] --> TC002["TC-002<br/>Streams & TTY<br/>[Batch 2 | CP-04]"]
    TC002 --> TC003["TC-003<br/>Output Contracts<br/>[Batch 3A | CP-04]"]
    TC002 --> TC004["TC-004<br/>Errors & Exit Codes<br/>[Batch 3B | CP-04]"]
    TC004 --> TC005["TC-005<br/>Confirmations<br/>[Batch 4 | CP-04]"]
    TC003 --> TC006["TC-006<br/>Typer Adapter & Exports<br/>[Batch 5 | CP-04]"]
    TC005 --> TC006
    TC006 --> TC007["TC-007<br/>Command Discovery<br/>[Batch 6 | CP-04]"]
    TC007 --> TC008["TC-008<br/>Conformance & Boundary Suite<br/>[Batch 7 | CP-05]"]
    TC008 --> TC009["TC-009<br/>Example, CI Matrix & Release<br/>[Batch 8 | CP-06]"]
```

### Canonical Graph Metrics (`F-07` Reconciled)

* **Nodes (Vertices):** `9` (`TC-001` through `TC-009`)
* **Direct Edges (in Mermaid DAG):** `9` (`TC-001→TC-002`, `TC-002→TC-003`, `TC-002→TC-004`, `TC-004→TC-005`, `TC-003→TC-006`, `TC-005→TC-006`, `TC-006→TC-007`, `TC-007→TC-008`, `TC-008→TC-009`)
* **Transitive (Expanded) Dependency Pairs:** `34` ancestor-descendant pairs (`0 + 1 + 2 + 2 + 3 + 5 + 6 + 7 + 8`)
* **Cycles:** `0` (Verified strict DAG)
* **Root Node (`in-degree = 0`):** `TC-001`
* **Sink Node (`out-degree = 0`):** `TC-009`
* **Critical Path:** `TC-001 → TC-002 → TC-004 → TC-005 → TC-006 → TC-007 → TC-008 → TC-009` (`8` sequential stages / `7` direct edges)
* **Execution Batch Count:** `8` batches

---

## 3. Shared-File Ownership & Serialized Modification Policy (`F-08`)

1. **`src/cliforge/__init__.py`:**
   * **`TC-001` (Batch 1 — Initializer):** Creates `src/cliforge/__init__.py` with `__version__`, `__all__ = ["__version__"]`, and the PEP 562 `__getattr__` lazy-export mechanism.
   * **`TC-002`, `TC-003`, `TC-004`, `TC-005` (Batches 2–4 — Prohibited from Editing `__init__.py`):** Create and test their own modules independently. Consequently, **Batch 3 (`TC-003` || `TC-004`)** executes in parallel with **100% disjoint files**.
   * **`TC-006` (Batch 5 — Centralized Public API Export Assembly):** Registers all core exports (`core`, `output`, `errors`, `exit_codes`, `confirmation`) and lazy PEP 562 adapter exports (`CLIForge`, `adapt_typer`, `CLIForgeConfigurationError`) in `src/cliforge/__init__.py`.
   * **`TC-007` (Batch 6 — Serialized Extension):** Appends discovery exports (`discover_commands`, `DiscoveryDocument`, `CommandDescriptor`, `ParameterDescriptor`) to `src/cliforge/__init__.py`.
   * **`TC-008` (Batch 7 — Serialized Extension):** Appends testing exports (`StreamHarness`, `assert_json_result`, `assert_json_error`, `assert_discovery_document`, `assert_clean_error_streams`, `assert_no_raw_ansi`) to `src/cliforge/__init__.py`.
2. **`src/cliforge/adapters/typer.py`:** Created in `TC-006` (Batch 5) and extended sequentially with `--cliforge-discover` in `TC-007` (Batch 6).
3. **`README.md`:** Initial stub created in `TC-001` (Batch 1) and finalized in `TC-009` (Batch 8).

---

## 4. Dependency & Batch Execution Table (`8` Batches)

| Task ID | Batch | Direct Predecessor(s) | Transitive Ancestors | Owned Files (Disjoint / Serialized) | Target Checkpoint |
| --- | --- | --- | --- | --- | --- |
| **`TC-001`** | Batch 1 | None (Root) | `0` | `pyproject.toml`, `README.md` (stub), `src/cliforge/_version.py`, `src/cliforge/py.typed`, `src/cliforge/__init__.py` (initial + PEP 562), `src/cliforge/adapters/__init__.py`, `tests/__init__.py`, `tests/test_package_foundation.py`, `tests/test_typer_smoke.py` | `CP-03` |
| **`TC-002`** | Batch 2 | `TC-001` | `1` | `src/cliforge/core.py`, `tests/test_core_streams.py` | `CP-04` |
| **`TC-003`** | Batch 3A (Parallel with `TC-004`) | `TC-002` | `2` | `src/cliforge/output.py`, `tests/test_output_contracts.py` (**Must NOT edit `__init__.py`**) | `CP-04` |
| **`TC-004`** | Batch 3B (Parallel with `TC-003`) | `TC-002` | `2` | `src/cliforge/exit_codes.py`, `src/cliforge/errors.py`, `tests/test_errors_and_exits.py` (**Must NOT edit `__init__.py`**) | `CP-04` |
| **`TC-005`** | Batch 4 | `TC-004` | `3` | `src/cliforge/confirmation.py`, `tests/test_confirmation.py` (**Must NOT edit `__init__.py`**) | `CP-04` |
| **`TC-006`** | Batch 5 | `TC-003`, `TC-005` | `5` | `src/cliforge/adapters/typer.py`, `src/cliforge/adapters/__init__.py`, `src/cliforge/__init__.py` (centralized export assembly), `tests/test_typer_adapter.py`, `tests/test_legacy_compat.py` | `CP-04` |
| **`TC-007`** | Batch 6 | `TC-006` | `6` | `src/cliforge/discovery.py`, `src/cliforge/adapters/typer.py` (`--cliforge-discover`), `src/cliforge/__init__.py` (discovery exports), `tests/test_discovery.py` | `CP-04` |
| **`TC-008`** | Batch 7 | `TC-007` | `7` | `src/cliforge/testing.py`, `src/cliforge/__init__.py` (testing exports), `tests/test_conformance.py`, `tests/test_determinism_properties.py`, `tests/test_subprocess.py`, `tests/test_architecture_boundaries.py`, `tests/test_docs_consistency.py` | `CP-05` |
| **`TC-009`** | Batch 8 | `TC-008` | `8` | `examples/task_runner_cli.py`, `README.md` (final), `.github/workflows/compatibility.yml` (`[PROPOSED]`), `tests/test_example_integration.py`, `tests/test_compatibility_matrix.py` | `CP-06` |
