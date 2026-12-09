# CLIForge Machine-Readable Protocol Specification (`v1.0`)

*(Authoritative source for all wire-level JSON schemas, field names, and `error.code` strings.)*

## 1. Protocol Overview and Versioning
CLIForge defines a deterministic, versioned JSON interoperability protocol (`protocol_version: "1.0"`) across three message kinds:
1. **`result`** (`cliforge.result.v1`) — Successful structured command output on `stdout`.
2. **`error`** (`cliforge.error.v1`) — Structured failure response on `stderr`.
3. **`discovery`** (`cliforge.discovery.v1`) — Machine-readable command and schema catalog on `stdout`.

### Global CLI Option Positioning & Interaction Rules
* **Dual Positioning (`H-2`):** CLIForge global options (`--output`, `--yes`, `--cliforge-discover`) are accepted both **before** a subcommand (`app --output json --yes cmd`) and **after** a subcommand (`app cmd --output json --yes`). When specified in both positions, the leaf/rightmost explicit value overrides the root value.
* **Discovery Precedence (`L-2`):** Passing `--cliforge-discover` (in either root or leaf position) ALWAYS emits canonical `cliforge.discovery.v1` JSON to `stdout` and exits `0`, regardless of `--output auto|human|json` or `stdout` TTY state.

### Versioning and Compatibility Rules
* **Major Version (`"1.x"` → `"2.0"`):** Incremented if any required field is removed, renamed, or changes type.
* **Minor / Additive Evolution (`"1.0"` → `"1.1"`):** New optional fields may be added to envelopes; automated consumers MUST ignore unknown keys (`additionalProperties` tolerance).
* **No Nondeterministic Fields:** Protocol messages MUST NOT include current timestamps, random UUIDs, process IDs, or host-specific paths unless explicitly part of a command's Pydantic `data` model.

### Canonical JSON Serialization & Framing Rules
All protocol payloads MUST be serialized in memory as a single atomic frame with:
* Encoding: UTF-8 (`ensure_ascii=False`)
* Key ordering: Lexicographical (`sort_keys=True`) at every nesting level
* Formatting: Compact canonical separators (`separators=(",", ":")`) terminated by a single LF `\n` (`0x0A`) across all platforms
* Numeric strictness: `allow_nan=False` (`NaN` and `Infinity` are rejected as `OUTPUT_SERIALIZATION_ERROR`)
* ANSI escape handling (`L-2`): CLIForge never injects ANSI sequences into JSON output; any ASCII ESC (`0x1B`) inside user string fields is escaped as `\u001b` per RFC 8259 so raw `0x1B` bytes never appear on `stdout` in JSON mode.
* Broken pipe handling (`L-2`): If the consumer closes `stdout` early (`BrokenPipeError`), CLIForge exits cleanly without emitting a secondary `INTERNAL_ERROR` envelope.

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