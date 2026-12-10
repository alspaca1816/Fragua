# CLIForge Machine-Readable Protocol Specification (`v1.0`)

## 1. Protocol Overview and Versioning
CLIForge defines a deterministic, versioned JSON interoperability protocol (`protocol_version: "1.0"`) across three message kinds:
1. **`result`** (`cliforge.result.v1`) — Successful structured command output on `stdout`.
2. **`error`** (`cliforge.error.v1`) — Structured failure response on `stderr`.
3. **`discovery`** (`cliforge.discovery.v1`) — Machine-readable command and schema catalog on `stdout`.

### Versioning and Compatibility Rules
* **Major Version (`"1.x"` → `"2.0"`):** Incremented if any required field is removed, renamed, or changes type.
* **Minor / Additive Evolution (`"1.0"` → `"1.1"`):** New optional fields may be added to envelopes; automated consumers MUST ignore unknown keys (`additionalProperties` tolerance).
* **No Nondeterministic Fields:** Protocol messages MUST NOT include current timestamps, random UUIDs, process IDs, or host-specific paths unless explicitly part of a command's Pydantic `data` model.

### Canonical JSON Serialization Rules
All protocol payloads MUST be serialized with:
* Encoding: UTF-8 (`ensure_ascii=False`)
* Key ordering: Lexicographical (`sort_keys=True`)
* Formatting: Compact canonical separators (`separators=(",", ":")`) terminated by a single `\n` (`0x0A`)
* Numeric strictness: `allow_nan=False` (`NaN` and `Infinity` are rejected as `OUTPUT_SERIALIZATION_ERROR`)
* ANSI sequences: Zero ANSI escape codes permitted anywhere in JSON streams

---

## 2. Contract 1: Successful Command Result (`cliforge.result.v1`)

### Purpose
Delivers validated, deterministic structured output from a CLIForge-managed command to `stdout`.

### Schema Definition

| Field | Type | Required | Description |
|---|---|---|---|
| `protocol_version` | `string` | Yes | Fixed protocol version string: `"1.0"`. |
| `kind` | `string` | Yes | Fixed discriminator: `"result"`. |
| `ok` | `boolean` | Yes | Fixed success indicator: `true`. |
| `command` | `string` | Yes | Space-delimited canonical command path (e.g., `"deploy"` or `"users create"`). |
| `data` | `object` | Yes | JSON-serialized representation of the command's validated Pydantic v2 `BaseModel`. |

### Type Serialization Rules inside `data`
* `Decimal` → Exact decimal string (`"19.95"`).
* `datetime` / `date` / `time` → ISO-8601 string (`"2026-12-07T22:45:00Z"`).
* `UUID` → Lowercase hyphenated string (`"550e8400-e29b-41d4-a716-446655440000"`).
* `Enum` / `StrEnum` / `IntEnum` → Underlying `.value`.
* `Optional[T]` (`None`) → Emitted explicitly as `null` (keys are retained for structural stability).
* Nested `BaseModel` → Recursively validated and serialized with sorted keys.

### Golden Fixture 1: Successful Command Result (`stdout`)
```json
{"command":"deploy","data":{"replicas":3,"service":"billing-api","status":"deployed"},"kind":"result","ok":true,"protocol_version":"1.0"}

```

---

## 3. Contract 2: Structured Error Response (`cliforge.error.v1`)

### Purpose

Reports any CLI, validation, confirmation, output, or execution failure deterministically on `stderr` while keeping `stdout` strictly empty (`0` bytes).

### Schema Definition

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `protocol_version` | `string` | Yes | Fixed protocol version string: `"1.0"`. |
| `kind` | `string` | Yes | Fixed discriminator: `"error"`. |
| `ok` | `boolean` | Yes | Fixed failure indicator: `false`. |
| `error` | `object` | Yes | Structured error payload (fields below). |
| `error.code` | `string` | Yes | Stable upper-snake-case machine error code. |
| `error.category` | `string` | Yes | One of: `"usage"`, `"validation"`, `"confirmation"`, `"cancellation"`, `"output"`, `"unsupported"`, `"execution"`, `"internal"`. |
| `error.message` | `string` | Yes | Redacted human-readable description of the failure. |
| `error.exit_code` | `integer` | Yes | Exact numeric process exit code matching `ExitCode` registry (or preserved host exit code). |
| `error.command` | `string | null` | Yes | Resolved canonical command path, or `null` if failure occurred before command resolution. |
| `error.details` | `object` | Yes | Structured machine-readable context (`{}` when no additional details apply). |

### Canonical Error Codes and Exit-Code Mapping

| `error.code` | `error.category` | `error.exit_code` | Trigger Condition |
| --- | --- | --- | --- |
| `USAGE_ERROR` | `"usage"` | `2` | Unknown flag, missing required argument, or Click/Typer syntax error. |
| `VALIDATION_ERROR` | `"validation"` | `2` | Parameter type or Pydantic input validation failure in Typer/Click. |
| `USER_CANCELLED` | `"cancellation"` | `3` | Interactive operator declined confirmation prompt or triggered `click.Abort`. |
| `CONFIRMATION_REQUIRED` | `"confirmation"` | `4` | Operation requires confirmation, `stdin` is non-TTY, and `--yes` was omitted. |
| `OUTPUT_VALIDATION_ERROR` | `"output"` | `5` | Command return value failed `output_model.model_validate(...)`. |
| `OUTPUT_SERIALIZATION_ERROR` | `"output"` | `5` | Validated model could not serialize to strict JSON (e.g., `NaN`). |
| `UNSUPPORTED_OUTPUT_FORMAT` | `"unsupported"` | `6` | Explicit `--output json` requested for a legacy `human_only` command. |
| `COMMAND_ERROR` | `"execution"` | `1` (or host `N`) | Domain/runtime error raised via `CLIForgeError` or `typer.Exit(code=N)`. |
| `INTERNAL_ERROR` | `"internal"` | `10` | Unhandled unexpected exception in CLIForge or host callback. |
| `INTERRUPTED` | `"cancellation"` | `130` | Process interrupted via `SIGINT` (`KeyboardInterrupt`). |

### Golden Fixture 2A: Confirmation Required Error (`stderr`, exit code `4`)

```json
{"error":{"category":"confirmation","code":"CONFIRMATION_REQUIRED","command":"deploy","details":{"operation":"deploy","requires_yes":true},"exit_code":4,"message":"Operation 'deploy' requires explicit confirmation. Re-run with --yes in non-interactive mode."},"kind":"error","ok":false,"protocol_version":"1.0"}

```

### Golden Fixture 2B: Unsupported Output Format on Legacy Command (`stderr`, exit code `6`)

```json
{"error":{"category":"unsupported","code":"UNSUPPORTED_OUTPUT_FORMAT","command":"status","details":{"requested_mode":"json","supported_modes":["auto","human"]},"exit_code":6,"message":"Command 'status' does not declare a structured output contract and cannot emit JSON."},"kind":"error","ok":false,"protocol_version":"1.0"}

```

### Golden Fixture 2C: Output Validation Failure (`stderr`, exit code `5`)

```json
{"error":{"category":"output","code":"OUTPUT_VALIDATION_ERROR","command":"deploy","details":{"model":"DeployResult","validation_errors":[{"loc":["replicas"],"msg":"Input should be a valid integer","type":"int_type"}]},"exit_code":5,"message":"Command 'deploy' returned data that failed output contract validation."},"kind":"error","ok":false,"protocol_version":"1.0"}

```

---

## 4. Contract 3: Command Discovery Document (`cliforge.discovery.v1`)

### Purpose

Exposes a deterministic, side-effect-free catalog of an application's commands, parameters, confirmation requirements, and Pydantic JSON Schemas on `stdout`.

### Schema Definition

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `protocol_version` | `string` | Yes | Fixed protocol version string: `"1.0"`. |
| `kind` | `string` | Yes | Fixed discriminator: `"discovery"`. |
| `application` | `object` | Yes | `{"name": string, "version": string | null, "description": string | null}`. |
| `global_options` | `array<object>` | Yes | CLIForge-managed root options (`--output`, `--yes`, `--cliforge-discover`). |
| `commands` | `array<object>` | Yes | Lexicographically sorted list of visible leaf/group commands. |

#### Command Entry Object (`commands[]`)

* `path` (`string`, required): Space-separated command path (e.g., `"deploy"`).
* `name` (`string`, required): Leaf command name (e.g., `"deploy"`).
* `description` (`string | null`, required): Command help summary or `null`.
* `requires_confirmation` (`boolean`, required): `true` if `ConfirmationSpec` is attached.
* `confirmation_prompt` (`string | null`, required): Prompt text if `requires_confirmation` is `true`, else `null`.
* `supports_json` (`boolean`, required): `true` if `OutputContract` is attached, `false` for legacy commands.
* `supported_output_modes` (`array<string>`, required): `["auto", "human", "json"]` or `["auto", "human"]`.
* `parameters` (`array<object>`, required): Ordered parameter descriptors (`name`, `kind`, `opts`, `required`, `type`, `choices`, `multiple`, `description`, `default`, `has_default`, `default_redacted`).
* `output_contract` (`object | null`, required): `{"model_name": string, "json_schema": object}` when `supports_json` is `true`, else `null`.

### Golden Fixture 3: Discovery Document (`stdout`, exit code `0`)

```json
{"application":{"description":"Service deployment utility.","name":"svc-ctl","version":"1.0.0"},"commands":[{"confirmation_prompt":"Deploy service to production?","description":"Deploy a service to production.","name":"deploy","output_contract":{"json_schema":{"properties":{"replicas":{"title":"Replicas","type":"integer"},"service":{"title":"Service","type":"string"},"status":{"title":"Status","type":"string"}},"required":["service","replicas","status"],"title":"DeployResult","type":"object"},"model_name":"DeployResult"},"parameters":[{"choices":null,"default":null,"default_redacted":false,"description":null,"has_default":false,"kind":"argument","multiple":false,"name":"service","opts":["service"],"required":true,"type":"string"},{"choices":null,"default":2,"default_redacted":false,"description":null,"has_default":true,"kind":"option","multiple":false,"name":"replicas","opts":["--replicas"],"required":false,"type":"integer"}],"path":"deploy","requires_confirmation":true,"supported_output_modes":["auto","human","json"],"supports_json":true},{"confirmation_prompt":null,"description":"Check service status.","name":"status","output_contract":null,"parameters":[{"choices":null,"default":null,"default_redacted":false,"description":null,"has_default":false,"kind":"argument","multiple":false,"name":"service","opts":["service"],"required":true,"type":"string"}],"path":"status","requires_confirmation":false,"supported_output_modes":["auto","human"],"supports_json":false}],"global_options":[{"choices":["auto","human","json"],"default":"auto","description":"Select output format mode.","name":"output","opts":["--output"]},{"choices":null,"default":false,"description":"Confirm designated operations without prompting.","name":"yes","opts":["--yes"]},{"choices":null,"default":false,"description":"Emit machine-readable command discovery JSON and exit.","name":"cliforge_discover","opts":["--cliforge-discover"]}],"kind":"discovery","protocol_version":"1.0"}

```
