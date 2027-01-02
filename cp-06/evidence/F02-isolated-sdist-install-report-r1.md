# I — Isolated Sdist Installation Report (R1)

* **Environment (VERIFIED):** separate fresh venv `f02-venv-sdist` (Python 3.14.5) under external temp dir — **not** the wheel venv; same isolation hygiene (`-I`, no `PYTHONPATH`, empty temp cwd).
* **Install command:** `pip install <f02-fresh-dist>\cliforge-0.1.0.tar.gz` (SHA-256 `eaca340a…`) — exit `0` (`f02-sdist-install.log`): PEP 517 build isolation engaged (`Building wheel for cliforge (pyproject.toml): finished with status 'done'`; built wheel `cliforge-0.1.0-py3-none-any.whl` size 39,683, sha256 `a516757284af…` — identical to the fresh wheel of Report E), then `Successfully installed … cliforge-0.1.0 … typer-0.29.3 …`.
* **Smoke:** identical `f02_smoke.py` — **ALL_PASS 20/20** (`f02-sdist-smoke.log`, exit 0): site-packages origin, version, `typer==0.29.3` asserted, bare-import isolation, `py.typed`, six scenarios incl. strict-stderr `CONFIRMATION_REQUIRED` (rc4) and `COMMAND_ERROR` (rc1).

This is the first recorded isolated **install-from-sdist** evidence (previously UNVERIFIED): the narrowed sdist contains everything Hatchling needs (source + README + pyproject; PKG-INFO generated), builds the identical wheel, and installs cleanly. Not a repository-checkout install.

**QG-5 PASS** (both independent legs). Limitations: Windows/Python 3.14.5 Tier-2 only; hosted POSIX rerun with the new config remains required before CP-06 closure/publication (`F02-REM-REV-03`, D7).
