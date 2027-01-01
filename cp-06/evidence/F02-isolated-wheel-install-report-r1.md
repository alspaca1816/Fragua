# H — Isolated Wheel Installation Report (R1)

* **Environment (VERIFIED):** fresh venv `f02-venv-wheel` created with Python 3.14.5 (`cliforge-tc001-venv` interpreter) under external temp dir; `pip` upgraded in-venv; **no** repository source on path (`PYTHONPATH` removed, `-I` isolated mode, cwd = empty temp smoke dir).
* **Install command:** `pip install <f02-fresh-dist>\cliforge-0.1.0-py3-none-any.whl` (SHA-256 `a5167572…`) — exit `0` (`f02-wheel-install.log`): `Successfully installed … cliforge-0.1.0 … typer-0.29.3 …`.
* **Smoke (`f02_smoke.py`, 20 checks — ALL_PASS, `f02-wheel-smoke.log`, exit 0):** origin in venv `site-packages`; version `0.1.0`; **`typer==0.29.3` directly asserted** (addresses `F01-REV-02` hygiene prospectively); bare `import cliforge` leaves `typer`/`click` out of `sys.modules`; `py.typed` present; six example scenarios via installed package — discovery (rc0, kind=discovery, empty stderr), plan (rc0), run rejected (rc4, **strict** `json.loads(stderr)` == `CONFIRMATION_REQUIRED`, no warning-strip tolerance), run approved (rc0), status legacy (rc0), fail (rc1, strict `COMMAND_ERROR`).

*Harness note (VERIFIED):* non-TTY stdin supplied via empty PIPE (Windows DEVNULL reports TTY, yielding USER_CANCELLED rc3 — initial harness artifact, corrected and re-run to ALL_PASS; package behavior consistent in both modes).

**QG-5 (wheel leg) PASS.** Limitations: Windows/Python 3.14.5 Tier-2 local environment only (`F02-REM-REV-03`); no POSIX claim.
