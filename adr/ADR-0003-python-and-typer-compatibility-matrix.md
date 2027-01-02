# ADR-0003: Python, Typer, and Pydantic Compatibility Matrix

* **Status:** Accepted
* **Date:** 2026-12-08

## Context
Per Typer official release notes (`https://typer.tiangolo.com/release-notes/`), Typer `0.29.0` (2026-11-09) introduced Pydantic-based parameter validation requiring `pydantic >= 2.5.3`, Typer `0.29.2` dropped Python `3.10` support, and Typer `0.29.3` (2026-12-07) is the latest release. Typer `0.29.x` vendors Click internally (`typer._click`).

## Problem
CLIForge must define clean runtime and framework version bounds without duplicating Typer's Pydantic parameter validation, introducing an unnecessary external `click` dependency (`C-1`), or artificially blocking newer Python `3.14`/`3.15` interpreters (`M-3`).

## Decision
1. Declare `requires-python = ">=3.11"` in `pyproject.toml` (no `<3.14` upper cap). Document Python `3.11`–`3.13` as the tested target baseline and Python `3.14`–`3.15` as forward-compatible (untested until CI expansion).
2. *(Historical decision; dependency policy superseded 2026-12-31 — see Amendment History below.)* Declare runtime dependencies `pydantic>=2.5.3,<3.0.0` and `typer>=0.29.2,<1.0.0` only; do **not** declare standalone `click`.
2a. *(Active requirement as of 2026-12-31, owner-authorized amendment.)* Declare runtime dependencies `pydantic>=2.5.3,<3.0.0` and **`typer==0.29.3`** only; do **not** declare standalone `click`. The exact Typer pin supersedes the former broad `typer>=0.29.2,<1.0.0` declaration. Broader Typer compatibility remains **unverified** unless separately established through behavior-contract testing.
3. Emit a runtime `UserWarning` in `CLIForge` if instantiated under unsupported Typer/Pydantic versions.

## Alternatives Considered
* **Alternative A (Cap Python at `<3.14`):** Restrict `requires-python = ">=3.11,<3.14"`.
* **Alternative B (Support Python 3.10 via `typer<0.29.2`):** Pin older Typer releases.
* **Alternative C (Declare `click>=8.1.7` explicitly):** Add standalone Click to dependencies.

## Reasons for Rejecting Alternatives
* **Alternative A** violates PyPA packaging guidance against upper-capping Python versions.
* **Alternative B** prevents host apps from using Typer `0.29.2+` and forces maintaining dual parameter-validation behaviors.
* **Alternative C** is redundant because Typer `0.29.x` vendors Click (`typer._click`).

## Consequences
* Clean alignment with Typer `0.29.2+` and Python `3.11+` (`StrEnum`, `tomllib`).

## Risks
* Future Typer `0.30.0` changes to `typer.main.get_command`. Mitigated by `<1.0.0` bound and adapter isolation.

## Implementation Implications
* Configured in `TC-001` (`pyproject.toml`) and verified in `TC-009`.

## References
* `docs/COMPATIBILITY.md`
* Typer Release Notes: `https://typer.tiangolo.com/release-notes/`

## Amendment History

* **2026-12-31 — Owner-Authorized Amendment (`D-A exact Typer pin`, `[OWNER-APPROVED]`, `America/Bogota`; exact approval time not supplied):** Supersedes only the Typer dependency declaration of Decision 2. The former broad declaration `typer>=0.29.2,<1.0.0` is retained above as historical context and is replaced by the exact requirement `typer==0.29.3` (Decision 2a), reflected in `pyproject.toml` and enforced through the UV-generated `uv.lock`. Justification: the ratified G4-B EPIPE exception relies on verified Typer `0.29.3` native `typer.core._main` and `typer._click.utils.PacifyFlushWrapper` behavior, which is not established across the former broad range. Broader Typer compatibility remains unverified unless separately established by behavior-contract testing. Unrelated ADR decisions, constraints, historical status (`Accepted`, 2026-12-08), and rationale remain unchanged; the bounded G4-B architectural boundaries are retained, and no broader stream-rebinding exception is introduced. `TC-009/R1/F-01` remains a separate finding and is not automatically resolved by this pin.
* **2027-01-01 — `TC-009/R1/F-01` Formal Closure (`[OWNER-APPROVED]`, `America/Bogota`; exact approval time not supplied):** Formally closes `TC-009/R1/F-01` (MAJOR, public-distribution blocker) under its own ID. Original acceptance contract: correct the ordinary-install `UserWarning`-to-`stderr` contamination (clean structured `stderr` per `AC-ERR-01`/`CLI_PROTOCOL.md` §3) via warning isolation **or** narrowed `typer` bounds, then re-validate the clean install. D-A mitigation (Decision 2a above): exact `typer==0.29.3` in `pyproject.toml` and `uv.lock`, superseding the former `>=0.29.2,<1.0.0` range under which ordinary resolution selected Typer `0.35.0`; corroborated by UV lock consistency, fresh hosted dependency synchronization and POSIX behavioral validation (run `53068257076`, 489 passed / 0 failed / 0 skipped on all seven POSIX environments, fresh-build isolated-wheel verification passed), and independent F-01 review (`APPROVED WITH FINDINGS`, technically resolved awaiting formal ratification). Owner explicitly accepts residual `F01-REV-01` (the intentionally broad runtime gate still warns-and-probes if a non-`0.29.3` Typer is force-present in an unsupported host — retained by design, distinct from ordinary conforming installation behavior, where the exact pin selects `0.29.3` and no warning path is taken) and residual `F01-REV-02` (evidence-hygiene limitation: hosted clean-install checks strip a `UserWarning: CLIForge: Typer ` prefix defensively and do not directly assert the clean-venv Typer version, so version identity there is DERIVED from the exact pin plus successful resolution rather than directly logged — accepted as sufficient for closure on the corroborated pin/lock/hosted evidence). Disposition: `TC-009/R1/F-01` — **FORMALLY CLOSED** as of this entry. This closure decides no other finding: `TC-009/R1/F-02` remains open, and `F-REV-01`, `F-REV-03`–`F-REV-05`, `CI-WINDOWS-01`, `TC-009/R1/F-03`–`F-05`/`I-03` are preserved unchanged; CP-06 remains partially complete.