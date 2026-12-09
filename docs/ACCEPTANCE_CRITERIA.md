# CLIForge v0.1 Acceptance Criteria (`45` Binary Criteria)

Every criterion below is binary (`PASS` / `FAIL`) and must be verified with objective test or build evidence before closing `v0.1`:
* `AC-PKG`: `4` criteria (`AC-PKG-01`..`AC-PKG-04`)
* `AC-CORE`: `5` criteria (`AC-CORE-01`..`AC-CORE-05`)
* `AC-OUT`: `7` criteria (`AC-OUT-01`..`AC-OUT-07`)
* `AC-ERR`: `6` criteria (`AC-ERR-01`..`AC-ERR-06`)
* `AC-CONF`: `5` criteria (`AC-CONF-01`..`AC-CONF-05`)
* `AC-DISC`: `5` criteria (`AC-DISC-01`..`AC-DISC-05`)
* `AC-TYPER`: `5` criteria (`AC-TYPER-01`..`AC-TYPER-05`)
* `AC-TEST`: `4` criteria (`AC-TEST-01`..`AC-TEST-04`)
* `AC-DIST`: `4` criteria (`AC-DIST-01`..`AC-DIST-04`)
* **Total:** **`45` criteria**

## 1. Package-Level Acceptance (`AC-PKG`, `4` Criteria)
* **`AC-PKG-01`:** `pyproject.toml` uses `src/cliforge/` layout, `hatchling` build backend, `requires-python = ">=3.11"`, `pydantic>=2.5.3,<3.0.0`, and `typer>=0.29.2,<1.0.0` (with no standalone `click` dependency).
* **`AC-PKG-02`:** `import cliforge` succeeds from an installed wheel outside the source repository and exposes `__version__ == "0.1.0"` and `__all__`.
* **`AC-PKG-03`:** Importing the top-level `cliforge` package **and** the core modules `cliforge.core`, `cliforge.output`, `cliforge.errors`, `cliforge.exit_codes`, `cliforge.confirmation`, and `cliforge.discovery` in a clean Python process does not load `typer` or `click` into `sys.modules`; adapter symbols (`CLIForge`, `adapt_typer`) are re-exported lazily via a PEP 562 module-level `__getattr__`, so `typer` loads only when an adapter attribute is first accessed.
* **`AC-PKG-04`:** Authoritative quality gates `ruff check src tests examples`, `ruff format --check src tests examples`, and `mypy --strict src tests examples` exit with code `0`.

## 2. Core Behavior Acceptance (`AC-CORE`, `5` Criteria)
* **`AC-CORE-01`:** `StreamSet` accepts injectable `stdin`, `stdout`, and `stderr` objects and evaluates `.isatty()` independently on each stream.
* **`AC-CORE-02`:** Under `OutputMode.AUTO`, `stdout.isatty() == True` resolves to `ResolvedFormat.HUMAN`, and `stdout.isatty() == False` resolves to `ResolvedFormat.JSON`, across all 4 `stdin`/`stderr` TTY combinations.
* **`AC-CORE-03`:** `OutputMode.JSON` always resolves to `ResolvedFormat.JSON` even when `stdout.isatty() == True`.
* **`AC-CORE-04`:** `OutputMode.HUMAN` always resolves to `ResolvedFormat.HUMAN` even when `stdout.isatty() == False`.
* **`AC-CORE-05`:** Closed or mock streams lacking `.isatty()` safely evaluate `is_stream_tty(stream)` to `False` without raising `AttributeError`, `ValueError`, or `OSError`.

## 3. Output Acceptance (`AC-OUT`, `7` Criteria)
* **`AC-OUT-01`:** Commands with an `OutputContract` validate returned `BaseModel` or `dict` values against the declared Pydantic v2 model and emit `cliforge.result.v1` JSON to `stdout` terminated by a single LF (`\n`).
* **`AC-OUT-02`:** Serializing identical model instances 100 times produces byte-for-byte identical UTF-8 output (`sort_keys=True`, `separators=(",", ":")`).
* **`AC-OUT-03`:** `Decimal`, `datetime`, `UUID`, `Enum`, `None` optional fields, and nested `BaseModel` instances serialize cleanly without precision loss or `TypeError`.
* **`AC-OUT-04`:** JSON output on `stdout` contains zero raw ASCII ESC bytes (`\x1b`); any ESC characters inside string field values are escaped as `\u001b`.
* **`AC-OUT-05`:** Returning invalid model data writes `0` bytes to `stdout`, writes `cliforge.error.v1` (`code="OUTPUT_VALIDATION_ERROR"`) to `stderr`, and exits with code `5`; returning non-serializable values (`float("nan")`) writes `0` bytes to `stdout`, writes `cliforge.error.v1` (`code="OUTPUT_SERIALIZATION_ERROR"`) to `stderr`, and exits with code `5`.
* **`AC-OUT-06`:** Under `ResolvedFormat.HUMAN`, contract-enabled commands render readable human output to `stdout` without JSON envelope boilerplate.
* **`AC-OUT-07`:** Legacy commands without an `OutputContract` execute their original print/echo logic under `OutputMode.AUTO` regardless of `stdout` TTY state.

## 4. Error & Exit-Code Acceptance (`AC-ERR`, `6` Criteria)
* **`AC-ERR-01`:** All CLIForge-controlled pre/post-execution failures and contract-enabled command runtime failures leave `stdout` strictly empty (`0` bytes).
* **`AC-ERR-02`:** Under `ResolvedFormat.JSON` (or explicit `--output json`), failures write valid `cliforge.error.v1` JSON to `stderr` matching `CLI_PROTOCOL.md` §3.
* **`AC-ERR-03`:** Environment variables whose **names** match the authoritative sensitive-pattern registry (`*KEY*`, `*SECRET*`, `*TOKEN*`, `*PASSWORD*`, `*PASSWD*`, `*CREDENTIAL*`, `*AUTH*`, `*PRIVATE*`, `*DSN*`) and whose **values** have length `>= 6`, plus `Bearer`/`Basic` authorization header values, are replaced with `"[REDACTED]"` in error messages and details (authoritative registry: `ADR-0005` Decision 3; identical in `ARCHITECTURE.md` §9 and `TC-004` §4), and stack traces are omitted when `debug=False`.
* **`AC-ERR-04`:** Numeric exit codes match the `ExitCode` registry (`0` success, `1` command error, `2` usage/validation error, `3` user cancelled, `4` confirmation required, `5` output error, `6` unsupported output, `10` internal error, `130` interrupted).
* **`AC-ERR-05`:** Host commands raising `typer.Exit(code=42)` preserve exit code `42` while emitting `ErrorEnvelope` (`code="COMMAND_ERROR"`, `exit_code=42`, `details={"host_exit_code": 42}`) on `stderr`.
* **`AC-ERR-06`:** When a legacy `human_only` command writes output to `stdout` and subsequently raises an exception or `typer.Exit(code=1)`, prior `stdout` bytes remain intact while `stderr` receives the structured `cliforge.error.v1` envelope (or human error message).

## 5. Confirmation Acceptance (`AC-CONF`, `5` Criteria)
* **`AC-CONF-01`:** Commands with `ConfirmationSpec` prompt on `stderr` and read `stdin` when `stdin.isatty() == True` and `--yes` is not passed; `stdout` receives zero prompt bytes.
* **`AC-CONF-02`:** Answering `"y"` or `"yes"` (case-insensitive) proceeds to execute the command callback; answering `"n"`, `""`, or EOF aborts before the callback runs and exits with code `3` (`USER_CANCELLED`).
* **`AC-CONF-03`:** When `stdin.isatty() == False` and `--yes` is omitted, execution aborts before the callback runs with `CONFIRMATION_REQUIRED` on `stderr` and exit code `4`.
* **`AC-CONF-04`:** When `--yes` is passed (in either root or leaf position), confirmation-required commands proceed without prompting even when `stdin.isatty() == False`.
* **`AC-CONF-05`:** Invalid CLI parameters fail with exit code `2` (`USAGE_ERROR` or `VALIDATION_ERROR`) **before** any confirmation prompt is displayed or checked.

## 6. Discovery Acceptance (`AC-DISC`, `5` Criteria)
* **`AC-DISC-01`:** Passing `--cliforge-discover` writes valid `cliforge.discovery.v1` JSON to `stdout` and exits `0` without executing any command callback, regardless of `--output auto|human|json`.
* **`AC-DISC-02`:** Nested command groups, leaf commands (sorted by `path`), `global_options` (sorted by `name`), arguments, options, types, choice options, `requires_confirmation`, `supports_json`, and `output_contract.json_schema` appear deterministically.
* **`AC-DISC-03`:** Parameters backed by `envvar` or sensitive names have `default: null` and `default_redacted: true`.
* **`AC-DISC-04`:** Commands marked `hidden=True` in Typer are excluded from default discovery output.
* **`AC-DISC-05`:** Repeated discovery calls on the same application produce byte-for-byte identical JSON.

## 7. Typer Integration Acceptance (`AC-TYPER`, `5` Criteria)
* **`AC-TYPER-01`:** Wrapping an existing `typer.Typer` app with `CLIForge(app)` preserves existing command names, subcommand hierarchy, parameter types, Typer Pydantic validation, and `--help` output.
* **`AC-TYPER-02`:** Global `--output` and `--yes` options work both **before** subcommands (`app --output json --yes cmd`) and **after** subcommands (`app cmd --output json --yes`), with leaf values overriding root values.
* **`AC-TYPER-03`:** Passing `--output json` to a legacy `human_only` command fails before callback execution with exit code `6` (`UNSUPPORTED_OUTPUT_FORMAT`).
* **`AC-TYPER-04`:** Existing `@app.command()` decorators continue to work side-by-side with `@forge.command(...)`.
* **`AC-TYPER-05`:** When a wrapped Typer command raises `typer.Exit(code=R)` colliding with CLIForge's reserved exit codes `{2, 3, 4, 5, 6, 10, 130}`, CLIForge deterministically remaps the exit code to `1` (`COMMAND_ERROR`) with `details={"host_exit_code": R, "remapped_from_reserved": true}`.

## 8. Testing Acceptance (`AC-TEST`, `4` Criteria)
* **`AC-TEST-01`:** `cliforge.testing.StreamHarness` allows simulating arbitrary `stdin`/`stdout`/`stderr` TTY states in unit tests.
* **`AC-TEST-02`:** Hypothesis property tests verify JSON determinism, secret redaction, and exit-code invariants across generated inputs.
* **`AC-TEST-03`:** Real `subprocess.run` tests verify OS-level `stdout` bytes, `stderr` bytes, and process exit codes (`0, 1, 2, 3, 4, 5, 6`).
* **`AC-TEST-04`:** All 5 golden JSON fixtures in `tests/fixtures/` match protocol outputs byte-for-byte.

## 9. Distribution Acceptance (`AC-DIST`, `4` Criteria)
* **`AC-DIST-01`:** `python -m build` produces `dist/cliforge-0.1.0.tar.gz` and `dist/cliforge-0.1.0-py3-none-any.whl`.
* **`AC-DIST-02`:** `twine check dist/*` passes with zero warnings or errors.
* **`AC-DIST-03`:** Installing the wheel into a fresh virtual environment outside the repo allows running the reference Typer integration example end-to-end.
* **`AC-DIST-04`:** `py.typed` is included inside the built wheel distribution.