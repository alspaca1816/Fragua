# CLIForge Testing and Verification Strategy (`v0.1`)

## 1. Test Philosophy
CLIForge is a protocol boundary library. Unit tests alone cannot prove that `stdout` and `stderr` remain uncontaminated under real OS pipes or that exit codes propagate accurately through Typer. Verification combines four layers:
1. **Deterministic Unit & Property Tests** (fast in-memory execution with `StreamHarness` and `Hypothesis`).
2. **Adapter Integration Tests** (wrapping realistic multi-command `typer.Typer` applications).
3. **Golden Protocol Fixture Tests** (byte-for-byte comparison against `CLI_PROTOCOL.md` fixtures).
4. **Real OS Subprocess Tests** (`subprocess.run` executing installed commands with piped streams).

---

## 2. Verification Matrix by Domain

| Domain | Test Module | Required Assertions |
|---|---|---|
| **Core & TTY** | `tests/test_core_streams.py` | All 8 `stdin`/`stdout`/`stderr` TTY combinations; explicit `--output` overrides; closed/mock streams without `.isatty()`. |
| **Output Contracts** | `tests/test_output_contracts.py` | Valid Pydantic models, nested models, `Decimal`/`datetime`/`UUID`/`Enum`, `None` fields, `NaN` rejection (`OUTPUT_SERIALIZATION_ERROR`, `exit_code=5`), validation errors (`OUTPUT_VALIDATION_ERROR`, `exit_code=5`), `\u001b` ESC escaping in JSON, `BrokenPipeError` clean handling, human rendering. |
| **Errors & Exit Codes** | `tests/test_errors_and_exits.py` | Every `ExitCode` (`0,1,2,3,4,5,6,10,130`), `0`-byte `stdout` on CLIForge-controlled/contract errors, `SecretRedactor` scrubbing env vars/tokens, traceback suppression when `debug=False`, non-reserved host `typer.Exit(code=42)` preservation, reserved collision `typer.Exit(code=4)` remapping to `1` with `details.host_exit_code=4`. |
| **Confirmations** | `tests/test_confirmation.py` | TTY `"y"`/`"yes"` accepted; `"n"`/empty/EOF exits `3`; non-TTY without `--yes` exits `4`; non-TTY with `--yes` succeeds; side-effect spy proves callback never runs on rejection; invalid args exit `2` before prompt. |
| **Discovery** | `tests/test_discovery.py` | Nested groups, arguments, options, choices, safe defaults, `envvar`/secret default redaction, hidden command omission, sorted `global_options[]`, `--cliforge-discover` overriding `--output human`, JSON Schema export, side-effect spy proves `0` callbacks executed. |
| **Typer Integration & Legacy** | `tests/test_typer_adapter.py`, `tests/test_legacy_compat.py` | Pre-existing app wrapped via `CLIForge(app)` without rewriting commands; `--help` preserved; dual-position `--output` and `--yes` (before and after subcommands, leaf overrides root); legacy commands pass under `auto` and fail with `6` under `--output json`; **legacy command writing `stdout` before raising exception preserves prior `stdout` and emits `ErrorEnvelope` on `stderr`**. |
| **Determinism (Property)** | `tests/test_determinism_properties.py` | Hypothesis generates arbitrary nested models and secret strings; verifies identical JSON bytes across runs and zero secret leakage. |
| **Process-Level** | `tests/test_subprocess.py` | Real `subprocess.run([sys.executable, ...])` verifying actual OS `stdout` bytes (with LF `\n`), `stderr` bytes, piped `stdout`, and process `returncode` (`0, 1, 2, 3, 4, 5, 6`). |
| **Architecture Guard** | `tests/test_architecture_boundaries.py` | Verifies importing `cliforge.core`, `output`, `errors`, `exit_codes`, `confirmation`, `discovery` leaves `typer` and `click` absent from `sys.modules`. |

---

## 3. Golden Fixtures (`tests/fixtures/`)
Store the exact JSON strings defined in `docs/CLI_PROTOCOL.md` under:
* `tests/fixtures/result_deploy.golden.json`
* `tests/fixtures/error_confirmation_required.golden.json`
* `tests/fixtures/error_unsupported_output.golden.json`
* `tests/fixtures/error_output_validation.golden.json`
* `tests/fixtures/discovery_svc_ctl.golden.json`

---

## 4. Operating System Test Matrix & Packaging Verification
* **Tier-1 CI Platforms (`v0.1`):** Linux and macOS (POSIX).
* **Tier-2 Compatibility (`v0.1`):** Windows (cross-platform `sys.executable` subprocess invocation, explicit `encoding="utf-8"` and `newline="\n"` LF assertions).

### Clean-Environment Packaging Verification Procedure (`CP-3` and `CP-6`)
```bash
# 1. Run authoritative quality gates
uv run ruff check src tests examples
uv run ruff format --check src tests examples
uv run mypy --strict src tests examples
uv run pytest --cov=cliforge --cov-report=term-missing

# 2. Build sdist and wheel and validate metadata
uv run python -m build
uv run twine check dist/*

# 3. Inspect wheel contents (verify py.typed included and tests/examples excluded)
python -m zipfile -l dist/cliforge-0.1.0-py3-none-any.whl

# 4. Install wheel into an isolated temporary venv outside repo
python -m venv /tmp/cliforge-clean-venv
/tmp/cliforge-clean-venv/bin/pip install dist/cliforge-0.1.0-py3-none-any.whl

# 5. Verify import and run reference CLI from /tmp working directory
cd /tmp && /tmp/cliforge-clean-venv/bin/python -c "import cliforge; assert cliforge.__version__ == '0.1.0'"