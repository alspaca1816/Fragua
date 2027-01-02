## CLIForge

CLIForge (`cliforge`) is a Python library that adds deterministic JSON output contracts, stream-aware TTY negotiation, structured `stderr` error envelopes, stable numeric exit codes, pre-side-effect confirmation gating, and non-executing command discovery to existing Typer CLI applications.

It complements Typer rather than replacing it: Typer keeps ownership of argument parsing, option validation, and `--help`, while CLIForge adds an opt-in machine-readable protocol and lifecycle enforcement around commands.

## Version

Current package version: `0.1.0`.

This is a local development version. No public-index release has been published or authorized.

## Requirements

- Python: `requires-python = ">=3.11"` (Python 3.10 and earlier are unsupported).
- Runtime dependencies:
  - `pydantic>=2.5.3,<3.0.0`
  - `typer==0.29.3`
- No standalone `click` dependency: Typer vendors its Click integration internally, and CLIForge uses supported public Typer APIs plus structural typing protocols.

The declared ranges above are supported constraints from package metadata. They are not evidence that every Python/dependency combination has been runtime-verified. See [Compatibility Policy (Tier 1 and Tier 2)](#compatibility-policy-tier-1-and-tier-2).

## Installation

CLIForge `0.1.0` is not published on PyPI. No public-index installation path is available, and installing by bare package name from a public index is not documented or authorized. Public-index publication requires separate Owner authorization after CP-06; OD-04 remains in force.

Build a local wheel from a checkout and install that verified artifact into a virtual environment:

```bash
uv sync --locked --dev
uv run python -m build
uv run twine check dist/*
```

The build produces:

- `dist/cliforge-0.1.0-py3-none-any.whl`
- `dist/cliforge-0.1.0.tar.gz`

Install the local wheel from the repository root:

Linux/macOS:

```bash
python -m venv .venv-install
.venv-install/bin/python -m pip install dist/cliforge-0.1.0-py3-none-any.whl
```

Windows PowerShell:

```powershell
py -m venv .venv-install
.\.venv-install\Scripts\python.exe -m pip install dist\cliforge-0.1.0-py3-none-any.whl
```

Do not use `PYTHONPATH=src` to simulate installation when validating the built wheel.

## Quickstart

Create a small Typer application, wrap it with `CLIForge`, and opt existing commands into structured output:

```python
from __future__ import annotations

import typer
from pydantic import BaseModel

from cliforge import CLIForge, ConfirmationSpec

class PlanResult(BaseModel):
    task: str
    status: str

app = typer.Typer(help="Task utility.")
forge = CLIForge(app, version="0.1.0")

@forge.command(output_model=PlanResult)
def plan(task: str) -> PlanResult:
    """Plan a task."""
    return PlanResult(task=task, status="planned")

@forge.command(
    output_model=PlanResult,
    confirmation=ConfirmationSpec(prompt="Apply this plan?"),
)
def apply(task: str) -> PlanResult:
    """Apply a task plan after confirmation."""
    return PlanResult(task=task, status="applied")

@app.command()
def status(service: str) -> None:
    """Legacy human-only status command."""
    typer.echo(f"Service {service}: ready")

if __name__ == "__main__":
    app()
```

Run the structured command with explicit JSON output:

```bash
python app.py plan "write docs" --output json
```

## Integrating an Existing Typer Application

1. Keep your existing `typer.Typer` application and its commands.
2. Create `forge = CLIForge(app, version="0.1.0")`. The adapter accepts `config=ExecutionConfig(...)` and `version=...`; it does not replace Typer's parser or help system.
3. Existing `@app.command()` functions remain legacy human-only commands without changes.
4. Upgrade selected commands with `@forge.command(output_model=..., confirmation=...)` when they should support structured output and/or confirmation gating.

Structured commands must return a Pydantic v2 `BaseModel` instance (or data valid against the declared model). Do not call `print()` inside a contract-enabled command, because that would contaminate the protocol stream. CLIForge renders the validated model to `stdout` after the callback returns.

## Legacy Human-Only Commands

Existing Typer commands without an `output_model` declaration remain `human_only`. They write their own human output under `--output auto` or `--output human`. Requesting explicit `--output json` on a legacy command fails before the callback runs, with exit code `6` and an `UNSUPPORTED_OUTPUT_FORMAT` error envelope on `stderr` (`stdout` remains empty).

The reference example’s legacy command is `status`:

```bash
python examples/task_runner_cli.py status alpha
```

Expected human output, exit code `0`:

```text
Service alpha: ready (simulated)
```

```bash
python examples/task_runner_cli.py status alpha --output json
```

This exits `6` and writes `UNSUPPORTED_OUTPUT_FORMAT` JSON to `stderr` with no stdout bytes.

## Structured Commands and Pydantic Output Contracts

Declare a Pydantic v2 model and attach it with `@forge.command(output_model=Model)`. The reference example defines `TaskPlan` and `TaskRun` in `examples/task_runner_cli.py`:

```python
from pydantic import BaseModel
from cliforge import CLIForge, ConfirmationSpec

class TaskPlan(BaseModel):
    task: str
    priority: str = "normal"
    status: str = "planned"

app = typer.Typer(name="task-runner", help="Harmless task-runner demonstration.")
forge = CLIForge(app, version="0.1.0")

@forge.command(output_model=TaskPlan)
def plan(task: str, priority: str = "normal") -> TaskPlan:
    """Build a structured task plan."""
    return TaskPlan(task=task, priority=priority, status="planned")
```

Successful structured output is a canonical `cliforge.result.v1` JSON envelope on `stdout`:

```bash
python examples/task_runner_cli.py plan "write docs" --priority high --output json
```

```json
{"command":"plan","data":{"priority":"high","status":"planned","task":"write docs"},"kind":"result","ok":true,"protocol_version":"1.0"}
```

The JSON is UTF-8, sorted by keys, compact, NaN/Infinity-free, ANSI-free, and terminated by a single LF (`\n`). In human mode (`--output human`), the structured result renders as sorted `key: value` lines:

```text
priority: high
status: planned
task: write docs
```

## JSON Output and Structured Errors

`--output auto` resolves to JSON when `stdout` is not a TTY and to human output when it is a TTY. `--output json` or `--output human` forces the format. Protocol output is deterministic and uses LF line endings independent of host line separators.

Failures from CLIForge-controlled paths write `0` bytes to `stdout` and emit a canonical `cliforge.error.v1` JSON envelope to `stderr` when JSON error formatting is active. The reference example includes a deterministic domain-error command:

```bash
python examples/task_runner_cli.py fail demo --output json
```

Exit code `1`, empty `stdout`, and `stderr`:

```json
{"error":{"category":"execution","code":"COMMAND_ERROR","command":"fail","details":{"simulated":true,"task":"demo"},"exit_code":1,"message":"Simulated failure for task 'demo'."},"kind":"error","ok":false,"protocol_version":"1.0"}
```

Stack traces are suppressed in ordinary non-debug execution. Environment-backed secrets and Bearer/Basic token values are redacted from error text.

## Confirmation Semantics and `--yes`

Attach `ConfirmationSpec(prompt="Run simulated task?", required=True)` to a command to gate it before its callback runs. The gate is evaluated after argument validation and before any protected side effect:

- Non-interactive `stdin` without `--yes` fails with exit code `4` (`CONFIRMATION_REQUIRED`) and zero stdout bytes; the protected callback does not run.
- `--yes` at the root or leaf position bypasses the prompt and lets the callback run.
- In an interactive TTY session, the prompt is written to `stderr` and read from `stdin`; declining (`n`, empty input, or EOF) exits with code `3` (`USER_CANCELLED`) and does not run the callback.
- Invalid command arguments fail with exit code `2` before confirmation is evaluated.

The reference `run` command is a harmless local simulation; it never sends messages, modifies user data, deletes files, or accesses credentials or external services:

```bash
python examples/task_runner_cli.py run demo
```

This exits `4` with `CONFIRMATION_REQUIRED` JSON on `stderr` and no stdout. Approve with either position:

```bash
python examples/task_runner_cli.py run demo --yes --output json
python examples/task_runner_cli.py --yes run demo --output json
```

Both exit `0` and emit:

```json
{"command":"run","data":{"simulated":true,"status":"simulated-complete","task":"demo"},"kind":"result","ok":true,"protocol_version":"1.0"}
```

## Non-Executing Command Discovery

CLIForge supports `--cliforge-discover` at the root position (`task_runner_cli.py --cliforge-discover`) and at applicable leaf positions (`task_runner_cli.py plan --cliforge-discover`). Discovery emits a canonical `cliforge.discovery.v1` document to `stdout`, exits `0`, and does not execute registered command callbacks or confirmation prompts. It always emits discovery JSON even when `--output human` is also supplied.

```bash
python examples/task_runner_cli.py --cliforge-discover
```

The document includes the `task-runner` application name, version `0.1.0`, the three global options, and sorted command entries for `fail`, `plan`, `run`, and `status`, including parameter metadata, confirmation metadata, and Pydantic JSON Schemas for structured commands. Programmatic inspection is available through `discover_commands(app)`.

## Global Options and Supported Positions

CLIForge injects three global options at both root and applicable leaf positions:

| Option | Values / meaning |
|---|---|
| `--output` | `auto`, `human`, or `json`. Leaf value overrides root value. |
| `--yes` | Boolean confirmation bypass at root or leaf position. |
| `--cliforge-discover` | Boolean discovery request at root or leaf position; emits discovery JSON and exits `0`. |

Examples of supported placement and leaf-over-root precedence:

```bash
python examples/task_runner_cli.py --output json plan "write docs" --priority high
python examples/task_runner_cli.py plan "write docs" --priority high --output json
python examples/task_runner_cli.py --output human plan "write docs" --priority high --output json
python examples/task_runner_cli.py --yes run demo --output json
python examples/task_runner_cli.py plan --cliforge-discover
```

In the third command, the leaf `--output json` overrides the root `--output human`, so the plan result is JSON.

## Reference Example Invocations

The complete runnable reference is `examples/task_runner_cli.py`. All commands are local simulations with no external side effects.

| Command | Expected behavior |
|---|---|
| `python examples/task_runner_cli.py status alpha` | Legacy human output `Service alpha: ready (simulated)`, exit `0`. |
| `python examples/task_runner_cli.py status alpha --output json` | Exit `6`, `UNSUPPORTED_OUTPUT_FORMAT` on `stderr`, empty `stdout`. |
| `python examples/task_runner_cli.py plan "write docs" --priority high --output json` | Structured `TaskPlan` result JSON on `stdout`, exit `0`. |
| `python examples/task_runner_cli.py run demo` | Exit `4`, `CONFIRMATION_REQUIRED` on `stderr`, callback not executed. |
| `python examples/task_runner_cli.py run demo --yes --output json` | Structured simulated `TaskRun` result on `stdout`, exit `0`. |
| `python examples/task_runner_cli.py fail demo --output json` | Exit `1`, `COMMAND_ERROR` on `stderr`, empty `stdout`. |
| `python examples/task_runner_cli.py --cliforge-discover` | Discovery JSON on `stdout`, exit `0`, no callbacks executed. |

## Testing and Development

Synchronize the locked development environment and run the Phase 2 quality gates from the repository root:

```bash
uv sync --locked --dev
uv run ruff check src tests examples
uv run ruff format --check src tests examples
uv run mypy --strict src tests examples
uv run pytest --cov=cliforge --cov-report=term-missing
```

Build and validate local distributions:

```bash
uv run python -m build
uv run twine check dist/*
```

The clean-environment wheel verification procedure uses a temporary virtual environment outside the repository and is documented in `docs/TESTING.md` §4. Local builds, `twine check`, and isolated installation are local verification only; they are not publication authorization.

## Compatibility Policy (Tier 1 and Tier 2)

The compatibility policy is defined in `docs/COMPATIBILITY.md` and ratified by owner decision OD-01 Option A:

- **Tier 1 (blocking CI targets):** Linux (`ubuntu-latest`) and macOS (`macos-latest`) across Python `3.11`, `3.12`, and `3.13` — six required matrix combinations.
- **Tier 2 (best-effort in `v0.1`):** Windows (`windows-latest`) across Python `3.11`–`3.13`. Windows is not promoted to a blocking Tier-1 matrix cell.
- **Forward compatibility:** Python `3.14` is configured as a non-blocking CI target with `continue-on-error: true`; Python `3.15` remains tracked as non-blocking and untested.
- **Legacy exclusion:** Python `<3.11` is explicitly excluded by `requires-python`.

`.github/workflows/compatibility.yml` declares the six Tier-1 cells plus the non-blocking Tier-2 Windows and Python `3.14` jobs, and runs the quality gates, tests, build, `twine check`, and isolated wheel verification. **Hosted CI evidence is attributed to the exact head it tested.** Historical run `53068257076` at head `fe608a6ae8c35e65d79c5a621255aef2392fc406` succeeded (six Tier-1 POSIX cells and Ubuntu Python `3.14`: `489 passed`, 0 failed, 0 skipped each; Windows Tier-2 failed only on the preserved `CI-WINDOWS-01` family). Final-head run `53221420749` at head `3650b7a0e241877dd5ba693dc2106742cb3e33d9` **failed**: two deterministic documentation/test-contract tests in `tests/test_compatibility_matrix.py` disagreed with the reconciled `docs/COMPATIBILITY.md`, so all six POSIX Tier-1 cells reported `2 failed, 487 passed` and the build/`twine`/isolated-wheel steps were skipped; that run is not a compatibility verification of `3650b7a`. Hosted verification of the remediation head is pending and no Tier-1 combination is claimed as verified for a later commit from this README.
