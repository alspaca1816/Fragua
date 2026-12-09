# CLIForge Future Backlog (Excluded from v0.1 MVP)

Items in this file are explicitly **out of scope** for CLIForge v0.1 (`TC-001` through `TC-009`). Coding agents must not implement these items during v0.1 delivery.

---

## BL-001 — Native Click Adapter (`cliforge.adapters.click`)
* **Description:** Provide a direct adapter (`adapt_click`) for standalone `click.Group` and `click.Command` applications that do not use Typer.
* **User / Engineering Value:** Enables teams with legacy pure-Click CLIs to adopt CLIForge's output contracts, structured errors, exit codes, and discovery without migrating to Typer.
* **Proposed Implementation Approach:** Add `src/cliforge/adapters/click.py` reusing `cliforge.core`, `output`, `errors`, `exit_codes`, `confirmation`, and `discovery` directly. Because `discovery.py` and `errors.py` rely on structural duck-typing protocols (`CommandLike`, `ParameterLike`, `UsageErrorLike`) rather than Typer-specific classes, standalone Click objects are structurally compatible out of the box.
* **Dependencies:** Stable v0.1 core and `cliforge.adapters.typer`.
* **Complexity Estimate:** Low
* **Risks:** Minor attribute differences across Click `8.1.x`–`8.2.x` releases.
* **Priority Recommendation:** High (first post-v0.1 feature).
* **Reason for Exclusion from v0.1:** MVP scope prioritizes Typer (`FR-001`) while keeping core modules framework-agnostic.

## BL-002 — Static Application Contract Linter (`cliforge-audit`)
* **Description:** Provide a CI check utility that inspects a CLIForge-wrapped application and flags commands missing `OutputContract`, missing help descriptions, or undocumented custom exit codes.
* **User / Engineering Value:** Allows engineering teams to enforce progressive migration of legacy `human_only` commands to full JSON contracts in CI.
* **Proposed Implementation Approach:** Build an inspection pass over `DiscoveryDocument` (`cliforge.discovery.v1`) with configurable policy rules.
* **Dependencies:** `TC-007` (Discovery Engine).
* **Complexity Estimate:** Low
* **Risks:** Premature strictness could discourage incremental adoption if presented as mandatory.
* **Priority Recommendation:** Medium.
* **Reason for Exclusion from v0.1:** v0.1 requires backward-compatible coexistence with legacy commands (`FR-003`).

## BL-003 — Batch Command Execution Protocol
* **Description:** Support executing a JSON array of command invocations over `stdin` (`--batch`) and streaming ordered `cliforge.result.v1` / `cliforge.error.v1` NDJSON lines to `stdout`/`stderr`.
* **User / Engineering Value:** Reduces process-spawn overhead when LLM agents execute multi-step workflows against a single CLI.
* **Proposed Implementation Approach:** Define `cliforge.batch.v1` request/response schemas and dispatch sequential sub-invocations within a shared `ExecutionContext`.
* **Dependencies:** Stable v0.1 protocol (`CLI_PROTOCOL.md`) and confirmation policy.
* **Complexity Estimate:** High
* **Risks:** State leakage across commands in a single Python process; complex partial-failure exit-code semantics.
* **Priority Recommendation:** Medium.
* **Reason for Exclusion from v0.1:** Explicitly deferred in Section 12 to keep v0.1 execution single-invocation and stateless.

## BL-004 — Standardized `--dry-run` Preview Contract
* **Description:** Add an optional `dry_run_handler` or preview mode to `ConfirmationSpec` so mutating commands can return a structured preview of planned changes without side effects.
* **User / Engineering Value:** Lets LLM agents and human operators inspect exact mutations before passing `--yes`.
* **Proposed Implementation Approach:** Extend `ConfirmationSpec` with `supports_dry_run: bool` and inject `--dry-run` on capable commands.
* **Dependencies:** `TC-005` (Confirmation Protocol) and `TC-006` (Typer Adapter).
* **Complexity Estimate:** Medium
* **Risks:** Requires host commands to implement dual preview/execute logic cleanly.
* **Priority Recommendation:** Medium.
* **Reason for Exclusion from v0.1:** Explicitly listed as post-MVP backlog in Section 12.

## BL-005 — Richer Input Contract Metadata
* **Description:** Allow commands to attach agent-facing parameter hints (semantic examples, idempotency markers, deprecation warnings) beyond standard Typer parameter annotations.
* **User / Engineering Value:** Improves tool-call accuracy for LLM agents consuming `cliforge.discovery.v1`.
* **Proposed Implementation Approach:** Provide a lightweight `ParamMeta` annotation helper read by `discovery.py` without altering Typer's validation behavior.
* **Dependencies:** `TC-007` (Discovery Engine).
* **Complexity Estimate:** Low
* **Risks:** Must not duplicate Pydantic/Typer validation rules.
* **Priority Recommendation:** Low.
* **Reason for Exclusion from v0.1:** Explicitly listed as post-MVP backlog in Section 12.

## BL-006 — Additional Framework Adapters (`argparse` / `Cyclopts`)
* **Description:** Support adapting standard library `argparse.ArgumentParser` and `Cyclopts` CLIs to CLIForge contracts.
* **User / Engineering Value:** Broadens CLIForge adoption across Python CLIs not built on Click/Typer.
* **Proposed Implementation Approach:** Implement thin adapter modules mapping framework parsers and exceptions to `ExecutionConfig`, `OutputContract`, and `ErrorEnvelope`.
* **Dependencies:** `BL-001` and proven multi-adapter core boundary.
* **Complexity Estimate:** High
* **Risks:** `argparse` lacks a unified command-tree object model comparable to Typer/Click groups.
* **Priority Recommendation:** Low.
* **Reason for Exclusion from v0.1:** Explicitly listed as post-MVP backlog in Section 12.