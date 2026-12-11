# CLIForge Acceptance Criteria Specification (`v0.1` — Reconciled)

*(Preserves all `45` original CP-1 acceptance criteria while staging `AC-PKG-03` across `CP-03`–`CP-05` per `F-11` and treating `OD-01`–`OD-04` Option A clauses as binding `[OWNER-RATIFIED]` constraints per `F-09`.)*

## 1. Package Foundation & Import Boundaries (`AC-PKG-01` through `AC-PKG-04`)
* **`AC-PKG-01` (`[APPROVED]` / `CMP-001`, `PKG-001`):** `pyproject.toml` defines `name = "cliforge"`, `requires-python = ">=3.11"`, `build-backend = "hatchling.build"`, runtime dependencies restricted to `pydantic>=2.5.3,<3.0.0` and `typer>=0.29.2,<1.0.0` (no standalone `click` under `OD-03` `[OWNER-RATIFIED]`), and no `[project.scripts]` executable entrypoint (`TC-001`).
* **`AC-PKG-02` (`[APPROVED]` / `PKG-001`):** `import cliforge` succeeds in a clean environment outside the repository and exposes `cliforge.__version__ == "0.1.0"` and `cliforge.__all__` (`TC-001`, `TC-009`).
* **`AC-PKG-03` — Staged Core Independence (`[APPROVED]` / `NFR-001`, `OD-03` `[OWNER-RATIFIED]` — `F-11`):**
  * **`AC-PKG-03a` (`CP-03` / `TC-001`):** Importing `cliforge` at the package root and inspecting its PEP 562 `__getattr__` lazy-export registry loads neither `typer` nor `click` in `sys.modules` (`tests/test_package_foundation.py`).
  * **`AC-PKG-03b` (`CP-04` / `TC-002`, `TC-003`, `TC-004`, `TC-005`, `TC-007`):** Each core module (`core`, `output`, `exit_codes`, `errors`, `confirmation`, `discovery`) verifies in its module unit test that importing it in a clean subprocess loads neither `typer` nor `click`.
  * **`AC-PKG-03c` (`CP-05` / `TC-008`):** The comprehensive automated architecture-boundary regression suite (`tests/test_architecture_boundaries.py`) verifies all `6` completed core modules simultaneously via AST and subprocess import checks.
* **`AC-PKG-04` (`[APPROVED]` / `PKG-001`):** Phase-appropriate quality gates (`ruff check`, `ruff format --check`, `mypy --strict`, `pytest --cov=cliforge`) pass with exit code `0` (`src tests` in `CP-03`–`CP-05`; `src tests examples` in `CP-06`).

## 2. Core Streams & TTY Negotiation (`AC-CORE-01` through `AC-CORE-05` — `TC-002`)
* **`AC-CORE-01` (`[APPROVED]`):** Under `OutputMode.AUTO`, `stdout.isatty() == True` resolves to `ResolvedFormat.HUMAN` across all `(stdin_tty, stderr_tty)` states.
* **`AC-CORE-02` (`[APPROVED]`):** Under `OutputMode.AUTO`, `stdout.isatty() == False` resolves to `ResolvedFormat.JSON` across all `(stdin_tty, stderr_tty)` states.
* **`AC-CORE-03` (`[APPROVED]`):** `OutputMode.JSON` forces `ResolvedFormat.JSON` even when `stdout.isatty() == True`.
* **`AC-CORE-04` (`[APPROVED]`):** `OutputMode.HUMAN` forces `ResolvedFormat.HUMAN` even when `stdout.isatty() == False`.
* **`AC-CORE-05` (`[APPROVED]`):** `is_stream_tty()` safely returns `False` on closed streams or custom stream objects lacking `.isatty()`.

## 3. Output Contracts & Serialization (`AC-OUT-01` through `AC-OUT-07` — `TC-003`, `TC-006`)
* **`AC-OUT-01` (`[APPROVED]`):** Valid Pydantic v2 `BaseModel` results serialize to canonical `cliforge.result.v1` JSON (`sort_keys=True`, `separators=(",", ":")`, `allow_nan=False`, trailing LF `\n`) matching Golden Fixture 1 byte-for-byte.
* **`AC-OUT-02` (`[APPROVED]`):** Repeated serialization of identical model data produces byte-for-byte identical JSON (`NFR-002`).
* **`AC-OUT-03` (`[APPROVED]`):** `Decimal`, UTC `datetime`, `UUID`, `Enum`, `None` optionals, and nested `BaseModel` fields serialize deterministically without error.
* **`AC-OUT-04` (`[APPROVED]`):** ASCII ESC bytes (`0x1b`) in string fields are escaped as `\u001b` in JSON output (`0` raw `0x1b` bytes on `stdout`).
* **`AC-OUT-05` (`[APPROVED]`):** Invalid return data or non-finite floats (`NaN`/`Inf`) write `0` bytes to `stdout` and fail with `ExitCode.OUTPUT_ERROR` (`5`).
* **`AC-OUT-06` (`[APPROVED]`):** Under `ResolvedFormat.HUMAN`, custom `human_renderer` or default key-value rendering writes human text (not JSON envelope) to `stdout`.
* **`AC-OUT-07` (`[APPROVED]`):** Legacy commands without `output_model` fail before execution with `ExitCode.UNSUPPORTED_OUTPUT` (`6`) and `0` bytes on `stdout` when `--output json` is explicitly passed.

## 4. Structured Errors & Exit Codes (`AC-ERR-01` through `AC-ERR-06` — `TC-004`, `TC-006`)
* **`AC-ERR-01` (`[APPROVED]`):** All CLIForge-controlled failures write `0` bytes to `stdout` and emit structured `cliforge.error.v1` JSON to `stderr`.
* **`AC-ERR-02` (`[APPROVED]`):** Serialized error envelopes match Golden Fixtures 2A, 2B, and 2C byte-for-byte.
* **`AC-ERR-03` (`[APPROVED]`):** Environment secrets and tokens are scrubbed with `"[REDACTED]"`, and stack traces are omitted unless `debug=True`.
* **`AC-ERR-04` (`[APPROVED]`):** Numeric `ExitCode` values (`0, 1, 2, 3, 4, 5, 6, 10, 130`) and wire `ErrorCode` values match `docs/CLI_PROTOCOL.md` and `ADR-0006` (`Accepted`).
* **`AC-ERR-05` (`[APPROVED]`):** Non-reserved host exit codes (`typer.Exit(code=42)`) are preserved, while reserved exit-code collisions (`{2, 3, 4, 5, 6, 10, 130}`) remap to `ExitCode.COMMAND_ERROR` (`1`) with `details.host_exit_code`.
* **`AC-ERR-06` (`[APPROVED]`):** If a legacy `human_only` command writes to `stdout` and then raises an exception mid-execution, prior `stdout` bytes remain intact while `stderr` receives `ErrorEnvelope`.

## 5. Confirmation Protocol (`AC-CONF-01` through `AC-CONF-05` — `TC-005`, `TC-006`)
* **`AC-CONF-01` (`[APPROVED]`):** Interactive confirmation prompts write exclusively to `stderr` and read from `stdin` without polluting `stdout`.
* **`AC-CONF-02` (`[APPROVED]`):** Interactive `"y"`/`"yes"` proceeds; `"n"`, empty input, or EOF aborts with `ExitCode.USER_CANCELLED` (`3`).
* **`AC-CONF-03` (`[APPROVED]`):** Non-interactive execution (`stdin` not TTY) without `--yes` fails before side effects with `ExitCode.CONFIRMATION_REQUIRED` (`4`) (Golden Fixture 2A).
* **`AC-CONF-04` (`[APPROVED]`):** Passing `--yes` bypasses interactive prompting in both TTY and non-TTY sessions. Root and leaf placement with leaf-overrides-root precedence is mandatory under `OD-02` Option A `[OWNER-RATIFIED]`.
* **`AC-CONF-05` (`[APPROVED]`):** CLI argument/option validation errors fail with `ExitCode.USAGE_ERROR` (`2`) before confirmation prompting runs.

## 6. Typer Adapter (`AC-TYPER-01` through `AC-TYPER-05` — `TC-006`)
* **`AC-TYPER-01` (`[APPROVED]`):** Wrapping an existing `typer.Typer` app preserves existing commands, nested `add_typer` groups, and `--help` output.
* **`AC-TYPER-02` (`[APPROVED]` / `OD-02` `[OWNER-RATIFIED]`):** Global CLIForge options (`--output`, `--yes`) work in root and leaf positions with leaf-overrides-root precedence.
* **`AC-TYPER-03` (`[APPROVED]`):** Legacy commands without `output_model` execute identically under `--output auto`.
* **`AC-TYPER-04` (`[APPROVED]`):** Contract-enabled commands and legacy commands coexist in the same `CLIForge`-wrapped Typer application.
* **`AC-TYPER-05` (`[APPROVED]`):** Host `typer.Exit` collisions remap deterministically per `AC-ERR-05`.

## 7. Non-Executing Command Discovery (`AC-DISC-01` through `AC-DISC-05` — `TC-007`)
* **`AC-DISC-01` (`[APPROVED]`):** `--cliforge-discover` emits canonical `cliforge.discovery.v1` JSON to `stdout` with `exit_code=0` and `0` command callback executions, even when `--output human` is specified. Root and leaf flag placement with leaf-overrides-root precedence is mandatory under `OD-02` Option A `[OWNER-RATIFIED]`.
* **`AC-DISC-02` (`[APPROVED]`):** Discovery output for the reference `svc-ctl` app matches Golden Fixture 3 byte-for-byte.
* **`AC-DISC-03` (`[APPROVED]`):** `envvar`-backed, sensitive-named, or non-JSON-serializable defaults emit `default: null, default_redacted: true`.
* **`AC-DISC-04` (`[APPROVED]`):** `hidden=True` commands are omitted by default unless `include_hidden=True`.
* **`AC-DISC-05` (`[APPROVED]`):** `commands[]` (sorted by `path`) and `global_options[]` (sorted by `name`) produce byte-for-byte deterministic JSON across repeated runs.

## 8. Testing & Distribution (`AC-TEST-01`..`04` & `AC-DIST-01`..`04` — `TC-008`, `TC-009`)
* **`AC-TEST-01` (`[APPROVED]`):** `StreamHarness` and assertion helpers validate result/error/discovery envelopes and stream separation.
* **`AC-TEST-02` (`[APPROVED]`):** Hypothesis property tests verify JSON determinism, secret redaction, and 8-state TTY invariants.
* **`AC-TEST-03` (`[APPROVED]`):** Real OS `subprocess` tests verify piped `stdout`/`stderr`, LF line endings, `BrokenPipeError`, and process exit codes.
* **`AC-TEST-04` (`[APPROVED]`):** All `5` golden JSON fixtures in `tests/fixtures/` pass byte-for-byte assertions.
* **`AC-DIST-01` (`[APPROVED]` / `OD-04` `[OWNER-RATIFIED]`):** `python -m build` produces valid `sdist` and `wheel` artifacts locally without uploading to PyPI.
* **`AC-DIST-02` (`[APPROVED]`):** `twine check dist/*` exits `0` with zero warnings or errors.
* **`AC-DIST-03` (`[APPROVED]`):** `examples/task_runner_cli.py` and `README.md` demonstrate legacy adoption, Pydantic output contracts, confirmations, structured errors, and discovery, and run cleanly in an isolated virtual environment outside the repo.
* **`AC-DIST-04` (`[APPROVED]`):** Built wheel includes `cliforge/py.typed` and excludes `tests/` and `examples/`.