# CLIForge Runtime, Framework, and OS Compatibility Matrix

## 1. Python and Package Dependency Matrix (`v0.1`)

| Dependency / Runtime | Declared Requirement | Verified / Target Baseline | Status | Verification Evidence & Notes |
|---|---|---|---|---|
| **Python** | `>=3.11` | `3.11`, `3.12`, `3.13` (tested baseline); `3.14`, `3.15` (forward-compatible) | Supported | Typer `0.29.2` dropped Python `3.10`. `pyproject.toml` sets `requires-python = ">=3.11"` without an artificial upper cap per PyPA best practices. Python `3.14`–`3.15` are syntactically supported but marked **untested** until CI runners execute them. |
| **Pydantic** | `>=2.5.3, <3.0.0` | `2.5.3+` (Pydantic v2) | Required | Matches Typer `0.29.0+` Pydantic v2 baseline (`model_validate`, `model_dump(mode="json")`, `model_json_schema()`). |
| **Typer** | `>=0.29.2, <1.0.0` | `0.29.2`, `0.29.3` | Required | Verified against Typer official release notes (`https://typer.tiangolo.com/release-notes/`, checked 2026-12-07). |
| **Click (External)** | **Not Declared** | Vendored inside `typer._click` | Excluded | Typer `0.29.x` vendors Click internally (`typer._click`). CLIForge does **not** declare external `click` in `pyproject.toml` and does **not** perform `isinstance(..., click.X)` checks. |

---

## 2. Typer Vendored Click Access Strategy (`C-1` / `OD-03`)

Because Typer `0.29.x` uses its vendored Click implementation (`typer._click`), command, parameter, and exception objects returned by `typer.main.get_command(app)` are instances of `typer._click` classes rather than any standalone `click` package.

CLIForge evaluates three access strategies:
1. **Strategy 1 — Structural Duck-Typing (`typing.Protocol` / `getattr`) [RECOMMENDED for `discovery.py` & `errors.py`]:** Inspects structural attributes (`commands`, `params`, `hidden`, `name`, `help`, `opts`, `required`, `multiple`, `default`, `envvar`, `type.choices`, `exit_code`, `format_message()`). Works identically on `typer._click` objects and external `click` objects with zero private imports.
2. **Strategy 2 — Private `typer._click` Imports [REJECTED]:** Importing `typer._click` couples CLIForge to private underscore internals that can break in patch releases.
3. **Strategy 3 — Public Typer APIs [RECOMMENDED for `cliforge.adapters.typer`]:** Uses `typer.Typer`, `typer.main.get_command`, `typer.Exit`, `typer.Abort`, and `typer.BadParameter`.

**Limitation:** Custom parameter types lacking a `.choices` attribute or standard type mapping report `"type": "unknown"` in `cliforge.discovery.v1` rather than failing inspection.

---

## 3. Operating System Support Policy (`M-4` / `OD-01`)

| OS Family | `v0.1` Support Tier | Platform Considerations & Mitigations |
|---|---|---|
| **Linux** | **Tier 1 (Officially Supported & CI-Tested)** | Native POSIX TTYs, `SIGINT` → `130`, LF (`\n`) framing. |
| **macOS** | **Tier 1 (Officially Supported & CI-Tested)** | Native POSIX TTYs, `SIGINT` → `130`, LF (`\n`) framing. |
| **Windows** | **Tier 2 (Best-Effort Compatible in `v0.1`; Tier-1 planned in `v0.2`)** | Pure-Python implementation avoids POSIX-only modules (`pty`, `fcntl`, `termios`). Enforces `encoding="utf-8"` and `newline="\n"` LF framing so CRLF translation does not corrupt canonical JSON. `KeyboardInterrupt` maps to exit code `130`. |

---

## 4. Verification Provenance & Out-of-Range Behavior
* **Authoritative Documentation Sources (Verified 2026-12-07):**
  * Typer Release Notes: `https://typer.tiangolo.com/release-notes/` (`0.29.0` Pydantic validation `>=2.5.3`; `0.29.2` Python `3.10` dropped; `0.29.3` latest).
  * Pydantic v2 JSON Schema Docs: `https://docs.pydantic.dev/latest/concepts/json_schema/`.
  * Python Packaging User Guide: `https://packaging.python.org/en/latest/`.
* **Local Runtime Inspection Status:** Pending builder execution at `CP-0` / `TC-001` start (no Python environment mounted during documentation authoring).
* **Out-of-Range Runtime Guard:** `CLIForge` inspects `typer.__version__` and `pydantic.__version__` at initialization and emits a `UserWarning` if running outside `typer>=0.29.2,<1.0.0` or `pydantic>=2.5.3,<3.0.0`.