# CLIForge System Architecture (`v0.1`)

## 1. Goals and Architectural Constraints
CLIForge provides a deterministic interoperability layer between existing Python CLI applications and automated consumers (LLM agents, shell pipelines, CI/CD runners) while preserving native human usability.

### Core Principles
1. **Complement, Never Compete:** Typer retains sole ownership of CLI argument tokenization, option parsing, parameter type conversion, Pydantic input validation, and `--help` generation.
2. **Explicit Contracts Over Magic:** Commands opt into structured machine output by declaring a Pydantic v2 `BaseModel` output contract, and opt into confirmation gating via an explicit `ConfirmationSpec`.
3. **Strict Stream Isolation:** `stdout` is reserved exclusively for primary command output (`cliforge.result.v1` JSON, `cliforge.discovery.v1` JSON, or human output). `stderr` carries structured error envelopes (`cliforge.error.v1`), interactive confirmation prompts, and diagnostics.
4. **No Global Monkey-Patching:** All I/O flows through an injectable `StreamSet` (`stdin`, `stdout`, `stderr`), enabling deterministic testing without mutating `sys.stdout`.
5. **Binding Dual-Position Options (`OD-02` Option A `[OWNER-RATIFIED]`):** `--output`, `--yes`, and `--cliforge-discover` must be accepted at both root and leaf positions, with the leaf/rightmost explicit value taking precedence over the root value.
6. **Binding Adapter Policy (`OD-03` Option A `[OWNER-RATIFIED]`):** `cliforge.adapters.typer` uses supported public Typer APIs; applicable core modules use structural `typing.Protocol` duck-typing. Standalone `click` dependencies and private `typer._click` imports are prohibited.
7. **Binding Platform and Distribution Policies:** Linux/macOS Tier 1 and Windows Tier 2 in `v0.1` are mandatory under `OD-01` Option A `[OWNER-RATIFIED]`; PyPI reservation and publication remain prohibited before explicit post-`CP-06` owner authorization under `OD-04` Option A `[OWNER-RATIFIED]`.

---

## 2. Existing Implementation vs. Target Architecture (`CP-0` Status)
* **CP-0 Baseline Status:** **Partially Complete (Documentation Baselined / Live Runtime Verification Pending at `TC-001` Start).** No implementation source files exist yet at the repository root. Live local Python interpreter (`>=3.11`) and toolchain (`uv`, `ruff`, `mypy`, `pytest`) verification will be recorded by Kimi K3.1 Pro as the opening step of `TC-001`.
* **Documented Upstream Constraints:** Per Typer official release notes (`https://typer.tiangolo.com/release-notes/`), Typer `0.29.0` (2026-11-09) introduced Pydantic-based parameter validation (`pydantic >= 2.5.3`), Typer `0.29.2` dropped Python `3.10`, and Typer `0.29.3` (2026-12-07) is the current release. Typer vendors Click internally (`typer._click`), so CLIForge avoids external `click` dependencies and inspects command objects via structural duck-typing (`ADR-0001`, `ADR-0003`).
* **Target Architecture (`v0.1`):** A self-contained `src/cliforge/` package consisting of six framework-independent core modules, one Typer adapter module (`CLIForge`), and one conformance testing module.

---

## 3. Component Architecture and Module Boundaries

```mermaid
flowchart TD
    Caller["Caller (Human / LLM Agent / CI Script)"] --> CLI["Host Typer Application"]
    CLI --> Adapter["cliforge.adapters.typer<br/>(CLIForge / adapt_typer)"]
    Adapter --> TyperParse["Typer<br/>(Parsing, Input Validation, --help)"]
    TyperParse --> Discovery["cliforge.discovery<br/>(Duck-Typed Non-Executing Tree & Schema Inspector)"]
    TyperParse --> Confirm["cliforge.confirmation<br/>(ConfirmationSpec & --yes Policy)"]
    Confirm --> Callback["Host Command Business Logic"]
    Callback --> Output["cliforge.output<br/>(OutputContract, JSON & Human Renderer)"]
    Adapter --> Core["cliforge.core<br/>(StreamSet, OutputMode, TTY Detection)"]
    Output --> Core
    Confirm --> Core
    Adapter --> Errors["cliforge.errors & cliforge.exit_codes<br/>(ErrorEnvelope, SecretRedactor, ExitCode)"]
    Errors --> Core
    Core --> Stdout["stdout (Result / Discovery / Human)"]
    Core --> Stderr["stderr (ErrorEnvelope / Prompts / Debug)"]

```

### Module Responsibilities

* `cliforge.core`: Defines `StreamSet`, `OutputMode` (`auto`, `human`, `json`), `ResolvedFormat` (`human`, `json`), `ExecutionConfig`, and independent per-stream TTY inspection (`is_stream_tty`).
* `cliforge.output`: Defines `OutputContract`, validates command return values against Pydantic v2 `BaseModel` schemas, serializes canonical deterministic JSON in memory before atomic write, renders human-readable text when `ResolvedFormat.HUMAN` is active, and handles `BrokenPipeError` cleanly.
* `cliforge.errors`: Defines the `CLIForgeError` exception hierarchy, `ErrorCode` (`StrEnum`), `ErrorEnvelope` (`cliforge.error.v1`), `SecretRedactor`, stack-trace suppression (`debug=False`), and duck-typed mapping from Typer/vendored-Click usage/exit exceptions.
* `cliforge.exit_codes`: Defines the `ExitCode` `IntEnum` registry (`0, 1, 2, 3, 4, 5, 6, 10, 130`) and deterministic collision-remapping rules for host custom exit codes (`ADR-0006`).
* `cliforge.confirmation`: Defines `ConfirmationSpec` and `enforce_confirmation`, evaluating `--yes` and `stdin.isatty()` prior to invoking command callbacks.
* `cliforge.discovery`: Walks the resolved command tree via structural duck-typing (`CommandLike` / `ParameterLike`) without executing callbacks, producing a deterministic `DiscoveryDocument` (`cliforge.discovery.v1`) with JSON Schemas and redacted defaults.
* `cliforge.adapters.typer`: Exposes `CLIForge` (and `adapt_typer`), registers `--output`, `--yes`, and `--cliforge-discover` in **both** root and leaf command positions with leaf precedence (`OD-02` Option A `[OWNER-RATIFIED]`; `ADR-0004` Accepted / `H-2`), uses supported public Typer APIs without standalone/private Click access (`OD-03` Option A `[OWNER-RATIFIED]`), wraps command callbacks with CLIForge lifecycle enforcement, and preserves legacy `human_only` commands.
* `cliforge.testing`: Provides `StreamHarness` and protocol assertion helpers for conformance verification.

---

## 4. Core Execution Model, Output Selection, and Stream Guarantees

### Global Option Positioning (`H-2` / `OD-02`)

CLIForge injects `--output`, `--yes`, and `--cliforge-discover` at **both** the root group level and each leaf subcommand so callers can place global flags before or after the subcommand name:

* `svc-ctl --output json --yes deploy api --replicas 3` (root position)
* `svc-ctl deploy api --replicas 3 --output json --yes` (leaf position)
* **Precedence Rule:** When specified in both positions, the leaf/rightmost explicit value overrides the root value, which overrides `ExecutionConfig` defaults (`output_mode=OutputMode.AUTO`, `yes=False`).
* `--cliforge-discover` always emits canonical `cliforge.discovery.v1` JSON to `stdout` and exits `0`, regardless of `--output` mode.

### Four-Category `stdout` / `stderr` Stream Guarantees (`H-1`)

CLIForge enforces realistic, verifiable stream invariants across four execution categories:

1. **CLIForge-Controlled Pre/Post-Execution Failures** (usage/validation errors, `CONFIRMATION_REQUIRED`, `USER_CANCELLED`, `UNSUPPORTED_OUTPUT_FORMAT`, `OUTPUT_VALIDATION_ERROR`, `OUTPUT_SERIALIZATION_ERROR`): CLIForge writes **strictly `0` bytes to `stdout**` and emits `cliforge.error.v1` (or human error text) to `stderr`.
2. **Contract-Enabled Commands (`OutputContract` declared) Failing at Runtime:** Because CLIForge validates and serializes the return value only after the callback returns cleanly, CLIForge writes **strictly `0` bytes to `stdout**` on failure and emits `cliforge.error.v1` to `stderr`. *(Contract-enabled commands must return structured models and must not call `print()` directly.)*
3. **Legacy `human_only` Commands (No `OutputContract`, running under `--output auto` or `--output human`):** Legacy commands write directly to `stdout` without buffering or monkey-patching (`ADR-0002`). If a legacy command writes output to `stdout` and subsequently raises an exception or `typer.Exit(code=N)`, **prior `stdout` bytes remain intact**, while CLIForge catches the failure and writes the structured `ErrorEnvelope` (when `stderr` is in JSON error mode) or human error line to `stderr`.
4. **Atomic Framing & `BrokenPipeError`:** CLIForge serializes JSON envelopes completely in memory (`json.dumps(...) + "\n"`) before issuing a single `.write()` + `.flush()`, preventing torn JSON lines. If a downstream reader closes `stdout` early (`BrokenPipeError`), CLIForge suppresses secondary error envelopes and exits cleanly without emitting a spurious `INTERNAL_ERROR`.

```mermaid
flowchart TD
    Start["Command Invoked with StreamSet & Global Options"] --> DiscoverCheck{"--cliforge-discover<br/>passed?"}
    DiscoverCheck -- Yes --> RunDiscover["Inspect Command Tree via Duck-Typing<br/>(Zero Callback Execution)"]
    RunDiscover --> WriteDisc["Write cliforge.discovery.v1 JSON to stdout"]
    WriteDisc --> Exit0["Exit 0 (SUCCESS)"]

    DiscoverCheck -- No --> Parse["Typer Parses Args & Validates Input Types"]
    Parse -- Usage / Validation Error --> MapUsage["Map to ErrorEnvelope<br/>(USAGE_ERROR / VALIDATION_ERROR, exit_code=2)"]
    MapUsage --> EmitErr["Emit Error to stderr (stdout = 0 bytes)"]

    Parse -- Validated --> ModeCheck{"Resolved --output mode<br/>(leaf overrides root)?"}
    ModeCheck -- json --> FormatJSON["ResolvedFormat = JSON"]
    ModeCheck -- human --> FormatHuman["ResolvedFormat = HUMAN"]
    ModeCheck -- auto --> TtyCheck{"streams.stdout.isatty()?"}
    TtyCheck -- True --> FormatHuman
    TtyCheck -- False --> FormatJSON

    FormatJSON --> LegacyCheck{"Command has<br/>OutputContract?"}
    LegacyCheck -- "No (human_only) & explicit --output json" --> UnsupportedErr["Map to UNSUPPORTED_OUTPUT_FORMAT<br/>(exit_code=6, stdout = 0 bytes)"]
    UnsupportedErr --> EmitErr
    LegacyCheck -- "No (human_only) & --output auto" --> LegacyRun["Execute Legacy Command Unmodified"]
    LegacyRun -- Success --> Exit0
    LegacyRun -- "Runtime Failure" --> LegacyErr["Preserve Prior stdout; Emit Error to stderr"]

    LegacyCheck -- Yes --> ConfirmGate["Evaluate Confirmation Policy"]
    FormatHuman --> ConfirmGate
    ConfirmGate --> ExecCallback["Execute Host Command Callback"]
    ExecCallback --> ValidateOut["Validate Return Value via OutputContract"]
    ValidateOut -- Invalid --> OutValErr["Map to OUTPUT_VALIDATION_ERROR<br/>(exit_code=5, stdout = 0 bytes)"]
    OutValErr --> EmitErr
    ValidateOut -- "Non-Serializable" --> OutSerErr["Map to OUTPUT_SERIALIZATION_ERROR<br/>(exit_code=5, stdout = 0 bytes)"]
    OutSerErr --> EmitErr
    ValidateOut -- Valid --> RenderOut["Atomic Write (JSON or Human) to stdout"]
    RenderOut --> Exit0

```

### Complete 8-State Stream Resolution Matrix (`--output auto`)

| `stdin` TTY | `stdout` TTY | `stderr` TTY | Resolved Output Format | Interactive Prompt Permitted | Typical Real-World Scenario |
| --- | --- | --- | --- | --- | --- |
| `True` | `True` | `True` | `HUMAN` | `Yes` | Standard interactive terminal session |
| `False` | `False` | `False` | `JSON` | `No` | LLM agent subprocess, CI/CD job, cron |
| `True` | `False` | `True` | `JSON` | `Yes` | Piped stdout (`mycli deploy \| jq .`) with live operator |
| `False` | `True` | `True` | `HUMAN` | `No` | Closed/redirected stdin (`</dev/null mycli run`) in terminal |
| `True` | `True` | `False` | `HUMAN` | `Yes` | Error stream redirected to file (`2>err.log`) |
| `True` | `False` | `False` | `JSON` | `Yes` | Both outputs redirected (`>out.json 2>err.log`) with TTY stdin |
| `False` | `True` | `False` | `HUMAN` | `No` | Non-interactive stdin/stderr with terminal stdout |
| `False` | `False` | `True` | `JSON` | `No` | Piped stdout with terminal stderr monitoring |

---

## 5. Error and Exit-Code Handling Flow (`M-1`, `M-2`)

```mermaid
flowchart TD
    ErrSource["Exception Raised During Execution"] --> Classify{"Exception Classification"}
    Classify -- "UsageErrorLike (Syntax / Missing Arg)" --> E2U["error.code=USAGE_ERROR<br/>exit_code=2"]
    Classify -- "ValidationErrorLike (Param / Pydantic Input)" --> E2V["error.code=VALIDATION_ERROR<br/>exit_code=2"]
    Classify -- "ConfirmationRequiredError" --> E4["error.code=CONFIRMATION_REQUIRED<br/>exit_code=4"]
    Classify -- "UserCancelledError / AbortLike" --> E3["error.code=USER_CANCELLED<br/>exit_code=3"]
    Classify -- "KeyboardInterrupt" --> E130["error.code=INTERRUPTED<br/>exit_code=130"]
    Classify -- "OutputValidationError" --> E5V["error.code=OUTPUT_VALIDATION_ERROR<br/>exit_code=5"]
    Classify -- "OutputSerializationError" --> E5S["error.code=OUTPUT_SERIALIZATION_ERROR<br/>exit_code=5"]
    Classify -- "UnsupportedOutputError" --> E6["error.code=UNSUPPORTED_OUTPUT_FORMAT<br/>exit_code=6"]
    Classify -- "typer.Exit / ExitExceptionLike(code=N)" --> HostCode{"Exit code N?"}
    HostCode -- "N == 0" --> Success["Exit 0 (No Error Envelope)"]
    HostCode -- "N == 1" --> E1["error.code=COMMAND_ERROR<br/>exit_code=1"]
    HostCode -- "N in {2,3,4,5,6,10,130} (Reserved Collision)" --> ERemap["error.code=COMMAND_ERROR<br/>exit_code=1 (details.host_exit_code=N)"]
    HostCode -- "Other N (Non-Reserved)" --> EN["error.code=COMMAND_ERROR<br/>exit_code=N (Preserved)"]
    Classify -- "CLIForgeError" --> E1
    Classify -- "Uncaught Exception" --> E10["error.code=INTERNAL_ERROR<br/>exit_code=10 (Safe Message)"]

    E2U & E2V & E4 & E3 & E130 & E5V & E5S & E6 & E1 & ERemap & EN & E10 --> Redact["Run SecretRedactor over Message & Details"]
    Redact --> DebugCheck{"debug=True?"}
    DebugCheck -- Yes --> AddTrace["Attach Redacted Traceback to stderr / details"]
    DebugCheck -- No --> OmitTrace["Suppress Traceback"]
    AddTrace & OmitTrace --> FormatCheck{"Error Format?<br/>(JSON if --output json or stdout non-TTY)"}
    FormatCheck -- JSON --> WriteStderrJSON["Write cliforge.error.v1 JSON to stderr"]
    FormatCheck -- Human --> WriteStderrHuman["Write 'Error [CODE]: message' to stderr"]
    WriteStderrJSON & WriteStderrHuman --> ExitProc["Exit(exit_code)"]

```

---

## 6. Confirmation Flow

```mermaid
flowchart TD
    CmdReady["Validated Arguments Ready"] --> ReqCheck{"Command requires_confirmation?"}
    ReqCheck -- No --> Proceed["Proceed to Host Callback (--yes is a safe no-op)"]
    ReqCheck -- Yes --> YesCheck{"--yes flag provided<br/>(root or leaf)?"}
    YesCheck -- Yes --> Proceed
    YesCheck -- No --> StdinCheck{"streams.stdin.isatty()?"}
    StdinCheck -- False --> FailNoTTY["Raise ConfirmationRequiredError<br/>(exit_code=4, zero side effects)"]
    StdinCheck -- True --> WritePrompt["Write '<prompt> [y/N]: ' to streams.stderr"]
    WritePrompt --> ReadAns["Read line from streams.stdin"]
    ReadAns --> AnsCheck{"Normalized answer in {'y', 'yes'}?"}
    AnsCheck -- Yes --> Proceed
    AnsCheck -- No / EOF --> FailCancel["Raise UserCancelledError<br/>(exit_code=3, zero side effects)"]

```

---

## 7. Command Discovery Flow

```mermaid
flowchart TD
    Trigger["discover_commands(app) or --cliforge-discover"] --> GetCmd["Obtain root command via typer.main.get_command(app)"]
    GetCmd --> WalkTree["Walk CommandLike Tree in Sorted Path Order<br/>(Zero Callback Execution)"]
    WalkTree --> HiddenFilter{"cmd.hidden == True?"}
    HiddenFilter -- "Yes (and include_hidden=False)" --> SkipCmd["Omit Command"]
    HiddenFilter -- No --> InspectParams["Inspect ParameterLike Objects<br/>(Exclude CLIForge Global Options)"]
    InspectParams --> SafeDefault{"Default static & non-sensitive?<br/>(No envvar, no secret name)"}
    SafeDefault -- Yes --> KeepDefault["Include JSON-safe default value"]
    SafeDefault -- No --> RedactDefault["Set default=null, default_redacted=true"]
    KeepDefault & RedactDefault --> InspectMeta["Read CLIForge Command Metadata<br/>(ConfirmationSpec & OutputContract)"]
    InspectMeta --> GenSchema{"OutputContract present?"}
    GenSchema -- Yes --> ExportSchema["Generate Pydantic model_json_schema()"]
    GenSchema -- No --> NullSchema["Set supports_json=false, output_contract=null"]
    ExportSchema & NullSchema --> Assemble["Assemble Deterministic cliforge.discovery.v1 JSON<br/>(global_options sorted by name)"]

```

---

## 8. Typer Integration API and Before/After Example

### Public Integration Surface

```python
from cliforge import CLIForge, ConfirmationSpec, OutputContract, adapt_typer

```

* `forge = CLIForge(app, name="mycli", version="1.2.0", config=ExecutionConfig())` (or `adapt_typer(...)`): Wraps an existing `typer.Typer` application and registers `--output`, `--yes`, and `--cliforge-discover` in both root and leaf positions.
* `@forge.command(output_model=DeployResult, confirmation=ConfirmationSpec(prompt="Deploy to production?"))`: Attaches an `OutputContract` and/or `ConfirmationSpec` to a command without altering Typer's parameter parsing or `--help` generation.
* Existing `@app.command()` functions that are not upgraded continue to operate as `human_only` legacy commands.
* **Lazy Adapter Exports (PEP 562):** The import surface above is provided without breaking the framework-import guarantee (`AC-PKG-03`): `src/cliforge/__init__.py` re-exports framework-independent core symbols (`ConfirmationSpec`, `OutputContract`, `ExitCode`, `ErrorCode`, `ErrorEnvelope`, `SecretRedactor`, `discover_commands`, `DiscoveryDocument`) eagerly, while adapter symbols (`CLIForge`, `adapt_typer`) are re-exported **lazily** through a module-level `__getattr__` (PEP 562) that imports `cliforge.adapters.typer` only on first attribute access. A bare `import cliforge` therefore leaves `typer` and `click` absent from `sys.modules` (asserted permanently by `tests/test_package_foundation.py`), while `from cliforge import CLIForge` resolves exactly as shown above.

### Illustrative Example: Existing Typer App Before and After Adoption

#### Before CLIForge (`legacy_app.py`)

```python
import typer

app = typer.Typer(help="Service deployment utility.")

@app.command()
def status(service: str) -> None:
    """Check service status."""
    typer.echo(f"Service {service}: healthy")

@app.command()
def deploy(service: str, replicas: int = 2) -> None:
    """Deploy a service to production."""
    if not typer.confirm(f"Deploy {service} with {replicas} replicas?"):
        raise typer.Abort()
    typer.echo(f"Deployed {service} ({replicas} replicas)")

if __name__ == "__main__":
    app()

```

#### After CLIForge (`cli_app.py`)

```python
from pydantic import BaseModel
import typer
from cliforge import CLIForge, ConfirmationSpec

class DeployResult(BaseModel):
    service: str
    replicas: int
    status: str

app = typer.Typer(help="Service deployment utility.")
forge = CLIForge(app, name="svc-ctl", version="1.0.0")

# 1. Existing legacy command remains untouched (human_only under auto; fails with exit 6 on --output json)
@app.command()
def status(service: str) -> None:
    """Check service status."""
    typer.echo(f"Service {service}: healthy")

# 2. Upgraded command declares Pydantic output contract + explicit confirmation policy
@forge.command(
    output_model=DeployResult,
    confirmation=ConfirmationSpec(prompt="Deploy service to production?"),
)
def deploy(service: str, replicas: int = 2) -> DeployResult:
    """Deploy a service to production."""
    return DeployResult(service=service, replicas=replicas, status="deployed")

if __name__ == "__main__":
    app()

```

### Observable Runtime Behavior After Adoption

* `svc-ctl --cliforge-discover` → Prints deterministic `cliforge.discovery.v1` JSON showing `status` (`supports_json: false`) and `deploy` (`supports_json: true`, `requires_confirmation: true`, plus `DeployResult` JSON Schema).
* `svc-ctl deploy api --replicas 3` (non-TTY, no `--yes`) → Exits with code `4` and writes `CONFIRMATION_REQUIRED` JSON envelope to `stderr` (`stdout` is `0` bytes).
* `svc-ctl deploy api --replicas 3 --yes` **or** `svc-ctl --yes deploy api --replicas 3` (piped `stdout`) → Writes `{"command":"deploy","data":{"replicas":3,"service":"api","status":"deployed"},"kind":"result","ok":true,"protocol_version":"1.0"}` to `stdout` and exits `0`.
* `svc-ctl status api --output json` **or** `svc-ctl --output json status api` → Exits with code `6` (`UNSUPPORTED_OUTPUT_FORMAT`) on `stderr` (`stdout` is `0` bytes).

---

## 9. Security, Privacy, and Reliability Controls

| Risk | Mitigation |
| --- | --- |
| Environment secrets leaked in error messages | `SecretRedactor` scrubs values of sensitive `os.environ` keys (`*KEY*`, `*SECRET*`, `*TOKEN*`, `*PASSWORD*`, `*PASSWD*`, `*CREDENTIAL*`, `*AUTH*`, `*PRIVATE*`, `*DSN*`, length `>= 6`) and Bearer/Basic auth headers before writing `stderr`. |
| Sensitive defaults leaked during discovery | `discovery.py` inspects `envvar` and sensitive parameter names; any env-backed or sensitive default is replaced with `default: null` and `default_redacted: true`. |
| Unintended side effects during `--cliforge-discover` | Discovery inspects command metadata trees statically via duck-typing and exits `0` before Typer invokes any command callback. |
| Destructive actions running unattended | `enforce_confirmation` executes after parameter validation and strictly before the host command callback, blocking non-TTY runs lacking `--yes` with `ExitCode.CONFIRMATION_REQUIRED` (`4`). |
| Malformed model output polluting `stdout` | Output validation and JSON serialization complete atomically in memory before writing to `stdout`. Validation or serialization failure redirects to `stderr` with `ExitCode.OUTPUT_ERROR` (`5`) and `0` bytes on `stdout`. |
| Downstream pipe closure (`BrokenPipeError`) | `BrokenPipeError` on `stdout` is caught cleanly without emitting spurious error envelopes or tracebacks. |
| Stack traces exposing internal paths/state | Tracebacks are suppressed by default (`debug=False`) and emitted only when `debug=True` after secret redaction. |