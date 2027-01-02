# E — Fresh Wheel/Sdist Build and Integrity Report (R1)

* **Build command (VERIFIED):** repository `.venv` Python (3.14.5) `-m build --outdir C:\Users\LENOVO\AppData\Local\Temp\opencode\cliforge-ci-posix-01\f02-fresh-dist` run from repository working tree; exit `0`; log `f02-fresh-build.log`.
* **Build environment:** isolated `venv+pip` per artifact; backend resolved **`hatchling==1.33.0`** both legs (log lines `Installed build dependency versions: - hatchling==1.33.0`). No upload to any index.
* **Provenance note (VERIFIED):** built from working tree including pre-existing local G4 `typer.py` docstring edit and the new `pyproject.toml` sdist section — matching independent review note `F02-REM-REV-01`. A temp-copy experiment with tracked files + identical config (`f02-exp1`, `buildA.log`, exit 0) produced the identical 15-member inventory before repository application.

| Artifact | Bytes | SHA-256 (full) |
|---|---:|---|
| `cliforge-0.1.0.tar.gz` (fresh sdist) | 34,013 | `eaca340a7464c3a2a2962527b1a2129cbf58ca5b35c1d7a7f86387e11d9e6424` |
| `cliforge-0.1.0-py3-none-any.whl` (fresh wheel) | 39,683 | `a516757284af32ae591016c1d905e821434818d990d4256e96dc3c54ec2880b8` |

Historical artifacts preserved untouched in repo `dist/`: sdist 310,389 B `950eeb8164…`, wheel 39,191 B `c06683e7…` (pre-D-A, quarantined/non-releasable, never uploaded).

**Fresh vs historical:** sdist shrinks 310,389 → 34,013 B (93 → 15 members); wheel 39,191 → 39,683 B (15 members both, metadata now `typer==0.29.3`). No build warnings beyond isolated-env notices in log.
