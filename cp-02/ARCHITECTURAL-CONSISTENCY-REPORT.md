# CP-02 Architectural Consistency Report (Reconciled)

* **Checkpoint:** `CP-02`
* **Date:** 2026-12-10
* **Last Updated:** 2026-12-13
* **Scope:** Cross-document consistency verification across `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/CLI_PROTOCOL.md`, `docs/COMPATIBILITY.md`, `docs/REQUIREMENTS.md`, `docs/ACCEPTANCE_CRITERIA.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/TESTING.md`, `adr/ADR-0001`–`ADR-0010`, `cp-02/*`, `task-cards/TC-001`–`TC-009`, and `tests/fixtures/*.golden.json`.

---

## 1. Governance & Evidence Boundary (`OBS-03`)
* **Owner-Ratified ADR Status (`[OWNER-CONFIRMED]`):** `adr/ADR-0001` through `adr/ADR-0010` carry status **`Accepted`** and are binding architectural decisions.
* **Owner-Ratified Decisions (`[OWNER-RATIFIED]`):** `OD-01` through `OD-04` were ratified as Option A on 2026-12-11 and are binding `v0.1` engineering constraints. `CP-02` closure and `CP-03` / `TC-001` were separately approved on 2026-12-13 (`[OWNER-APPROVED]`), and the documentation landing is verified at `1317243ebe7899174a714a7b507ac69b317433fd` (project-owner verification, 2026-12-13). `TC-001` is ready for its approved builder kickoff; implementation has not started, and `CP-04`–`CP-06` remain predecessor- and checkpoint-gated.
* **Unverified Runtime/CI Evidence (`[UNVERIFIED]`):** Live Python/toolchain versions (`ENV-01`) and GitHub Actions compatibility matrix execution (`F-06`) remain unexecuted until `CP-03` and `CP-06`. Ratification is policy evidence, not execution evidence.

---

## 2. Shared-File Ownership & Contention Resolution (`F-08`)
Unlike earlier drafts that falsely claimed contention was resolved while `TC-003` and `TC-005` both listed `src/cliforge/__init__.py`, shared-file modifications are now strictly governed by single-owner initialization plus serialized sequential updates:
1. **`src/cliforge/__init__.py`:**
   * `TC-001` (Batch 1): Creates `__init__.py` with `__version__`, `__all__ = ["__version__"]`, and the PEP 562 `__getattr__` lazy-export scaffold.
   * `TC-002` (Batch 2), `TC-003` (Batch 3A), `TC-004` (Batch 3B), `TC-005` (Batch 4): **Prohibited from modifying `__init__.py`**. Batch 3 (`TC-003` || `TC-004`) modifies completely disjoint files (`output.py` vs. `exit_codes.py`/`errors.py`).
   * `TC-006` (Batch 5): Single centralized owner assembling all core exports (`core`, `output`, `errors`, `exit_codes`, `confirmation`) and PEP 562 lazy adapter exports (`CLIForge`, `adapt_typer`, `CLIForgeConfigurationError`).
   * `TC-007` (Batch 6 — Serialized): Appends discovery exports (`discover_commands`, `DiscoveryDocument`, `CommandDescriptor`, `ParameterDescriptor`).
   * `TC-008` (Batch 7 — Serialized): Appends testing exports (`StreamHarness`, `assert_json_result`, `assert_json_error`, `assert_discovery_document`, `assert_clean_error_streams`, `assert_no_raw_ansi`).
2. **`src/cliforge/adapters/typer.py`:** Created in `TC-006` (Batch 5); extended sequentially with `--cliforge-discover` in `TC-007` (Batch 6).
3. **`README.md`:** Initial stub created in `TC-001` (Batch 1); finalized in `TC-009` (Batch 8).

---

## 3. Ten-Area Architectural Consistency Matrix

| # | Architectural Area | Authoritative Sources | Governance State | Task Card Ownership | Consistency Status |
|---|---|---|---|---|---|
| **1** | **Core / Adapter Boundaries & Lazy PEP 562 Exports** | `ARCHITECTURE.md` §3, `ADR-0001` (`Accepted`), `OD-03` Option A (`[OWNER-RATIFIED]`) | `ARCHITECTURE.md` `[APPROVED]`; `ADR-0001` `Accepted`; `OD-03` `[OWNER-RATIFIED]` | `TC-001` (`AC-PKG-03a`), `TC-002`–`005`, `TC-007` (`AC-PKG-03b`), `TC-006` (`adapters/typer.py`), `TC-008` (`AC-PKG-03c`) | **PASS** (`F-08` & `F-11` reconciled) |
| **2** | **Output Contracts & Deterministic JSON** | `ARCHITECTURE.md` §5, `CLI_PROTOCOL.md` §2, `ADR-0002` (`Accepted`), Golden Fixture 1 | `ARCHITECTURE.md` & `CLI_PROTOCOL.md` `[APPROVED]`; `ADR-0002` `Accepted` | `TC-003`, `TC-006`, `TC-008` | **PASS** |
| **3** | **Structured Errors & Exit-Code Registry** | `ARCHITECTURE.md` §5, `CLI_PROTOCOL.md` §3, `ADR-0005` & `ADR-0006` (`Accepted`), Golden Fixtures 2A–2C | `ARCHITECTURE.md` & `CLI_PROTOCOL.md` `[APPROVED]`; `ADR-0005`/`0006` `Accepted` | `TC-004`, `TC-006`, `TC-008` | **PASS** |
| **4** | **`stdout` / `stderr` Stream Separation** | `ARCHITECTURE.md` §4, `ACCEPTANCE_CRITERIA.md` | `[APPROVED]` | `TC-003`, `TC-004`, `TC-005`, `TC-006`, `TC-008` | **PASS** |
| **5** | **Per-Stream TTY & Output Mode Policy** | `ARCHITECTURE.md` §4, `ADR-0004` (`Accepted`) | `ARCHITECTURE.md` `[APPROVED]`; `ADR-0004` `Accepted` | `TC-002`, `TC-008` | **PASS** |
| **6** | **Explicit Confirmation Protocol** | `ARCHITECTURE.md` §6, `ADR-0007` (`Accepted`), `OD-02` Option A (`[OWNER-RATIFIED]`) | `ARCHITECTURE.md` `[APPROVED]`; `ADR-0007` `Accepted`; `OD-02` `[OWNER-RATIFIED]` | `TC-005`, `TC-006`, `TC-008` | **PASS** |
| **7** | **Non-Executing Command Discovery** | `ARCHITECTURE.md` §7, `CLI_PROTOCOL.md` §4, `ADR-0008` (`Accepted`), `OD-02` & `OD-03` Option A (`[OWNER-RATIFIED]`), Golden Fixture 3 | `ARCHITECTURE.md` & `CLI_PROTOCOL.md` `[APPROVED]`; `ADR-0008` `Accepted`; `OD-02`/`OD-03` `[OWNER-RATIFIED]` | `TC-007`, `TC-008` | **PASS** |
| **8** | **Compatibility Matrix & CI Verification** | `COMPATIBILITY.md`, `ADR-0003` (`Accepted`), `OD-01` Option A (`[OWNER-RATIFIED]`) | `COMPATIBILITY.md` `[APPROVED]`; `ADR-0003` `Accepted`; `OD-01` `[OWNER-RATIFIED]`; CI execution `[UNVERIFIED]` | `TC-001` (`ENV-01`), `TC-009` (`.github/workflows/compatibility.yml` `[PROPOSED]`) | **PASS** (`F-06` reconciled) |
| **9** | **Public API & Serialized Export Assembly** | `AGENTS.md` §2, `ARCHITECTURE.md` §8 | `[APPROVED]` | `TC-001` → `TC-006` → `TC-007` → `TC-008` | **PASS** (`F-08` reconciled) |
| **10** | **Packaging, Clean-Venv & Distribution** | `ADR-0009` & `ADR-0010` (`Accepted`), `OD-04` Option A (`[OWNER-RATIFIED]`) | `ADR-0009`/`0010` `Accepted`; `OD-04` `[OWNER-RATIFIED]` | `TC-001`, `TC-009` | **PASS** (`F-13` reconciled) |
