# ADR-0010: Development and Quality Toolchain Selection

* **Status:** Accepted
* **Date:** 2026-12-08

## Context
CLIForge requires deterministic formatting, linting, strict static type checking, property-based testing, coverage reporting, and distribution validation (`Section 11`).

## Problem
Installing overlapping tools or running inconsistent flags across `AGENTS.md`, `ACCEPTANCE_CRITERIA.md`, and Task Cards (`M-6`) causes verification drift.

## Decision
Select one focused tool per responsibility and enforce identical commands everywhere:
1. **`uv`:** Environment and dependency management (`uv sync --dev`).
2. **`ruff`:** Single unified linter and formatter (`uv run ruff check src tests examples` and `uv run ruff format --check src tests examples`).
3. **`mypy` (`--strict`):** Static type verification (`uv run mypy --strict src tests examples`).
4. **`pytest` + `pytest-cov` + `hypothesis`:** Unit, integration, subprocess, golden-fixture, and property-based contract tests (`uv run pytest --cov=cliforge --cov-report=term-missing`).
5. **`build` + `twine`:** PEP 517 wheel/sdist generation and distribution metadata validation (`uv run python -m build && uv run twine check dist/*`).

All development and quality-assurance tools (`ruff`, `mypy`, `pytest`, `pytest-cov`, `hypothesis`, `build`, and `twine`) are declared under PEP 735 `[dependency-groups].dev` in `pyproject.toml`. This keeps development tooling separate from runtime dependencies (`[project].dependencies`) and optional distribution extras (`[project.optional-dependencies]`).

The corresponding declaration is:

```toml
[dependency-groups]
dev = [
    "ruff",
    "mypy",
    "pytest",
    "pytest-cov",
    "hypothesis",
    "build",
    "twine",
]
```

## Alternatives Considered
* **Alternative A (`black` + `isort` + `flake8` + `pyright`):** Multi-tool stack.
* **Alternative B (Omit `hypothesis` property-based testing):** Rely solely on example-based unit tests.

## Reasons for Rejecting Alternatives
* **Alternative A** duplicates formatting/linting duties across four tools instead of `ruff`.
* **Alternative B** misses subtle edge cases in deterministic JSON serialization, secret redaction, and TTY state matrices.

## Consequences
* Fast, single-standard verification across all Task Cards and acceptance gates (`M-6`).

## Risks
* **`uv` availability:** If `uv` is unavailable, developers may use the non-`uv` pip fallback described under `## Development Workflow`. This fallback requires pip `>=25.1` for PEP 735 dependency-group support and access to a configured package index or a local cache/wheelhouse containing all required build, runtime, and development distributions. Ordinary pip installation commands do not inherently provide offline installation.

## Development Workflow

### Primary Environment Synchronization (`uv`)

From the repository root, synchronize the project environment and its PEP 735 development dependency group:

```bash
uv sync --dev
```

> **Warning — exact environment synchronization:** `uv sync` performs *exact* synchronization by default. It installs the project's resolved dependencies and its development group, and (when a build system is configured) installs the project itself as an editable package. It then removes any packages from the target environment that are not selected by the resolved project environment — including unrelated packages a developer may have installed manually into an existing project virtual environment. Inspect the existing environment before running exact synchronization. To retain extraneous packages, use `uv sync --inexact --dev`; note that packages conflicting with the project's resolved dependencies may still be removed. The `--no-install-project` flag skips installation of the current project itself, but it does **not** disable exact synchronization and does **not** prevent removal of extraneous packages. Neither `--inexact` nor `--no-install-project` is an environment backup or a complete preservation guarantee.

Execute quality gates, tests, and packaging checks through `uv run`, for example:

```bash
uv run ruff check src tests examples
uv run ruff format --check src tests examples
uv run mypy --strict src tests examples
uv run pytest --cov=cliforge --cov-report=term-missing
uv run python -m build && uv run twine check dist/*
```

Under UV's default dependency-group behavior, the `dev` group is included during both `uv sync` and `uv run`. The primary explicit synchronization command remains `uv sync --dev`.

The `src tests examples` command forms above are the complete Phase 2 (`TC-009` / `CP-06`) examples. During Phase 1 (`TC-001` through `TC-008`, before `examples/` exists), run Ruff and mypy against `src tests` only, following the phase-aware quality gates in `AGENTS.md` §4 and `docs/TESTING.md` §1. The pytest command remains unchanged.

#### Lockfile Policy

`uv.lock` is the project's committed dependency-resolution lockfile. It records the exact resolved versions for the UV-managed project environment. The following commands are run from the repository root after `pyproject.toml` is created and finalized during `TC-001`:

```bash
uv lock
```

```bash
uv lock --check
```

```bash
uv sync --locked --dev
```

1. Generate or update the lockfile with UV after `pyproject.toml` is created and finalized during `TC-001` (`uv lock`).
2. Validate lockfile freshness with `uv lock --check`.
3. Synchronize the development environment against the checked lock with `uv sync --locked --dev`.
4. Never manually author or edit `uv.lock`; it must always be generated and updated using UV and kept in synchronization with `pyproject.toml`.
5. Commit `uv.lock` to version control together with the project dependency metadata through the project owner's normal manual commit process. Do not commit the lockfile before `pyproject.toml` has been established.
6. The `--locked` form is an explicit lock-consistency validation and synchronization form; `uv sync --dev` remains the ordinary primary developer workflow.
7. The pip fallback is an independent resolver path: it does **not** consume or reproduce `uv.lock`. Pip resolves its own dependency set and may produce versions different from the UV-locked environment.

A correct, up-to-date lockfile does not prevent `uv sync` from removing extraneous packages under exact synchronization; the exact-synchronization warning above remains independently applicable.

### Non-uv Installation Fallback (`pip >= 25.1`)

When `uv` is unavailable, an isolated virtual environment using pip `>=25.1` may be used as an alternative installation workflow.

#### Operational Preconditions

- This is a non-UV alternative, not an inherently offline installation procedure.
- Installing or upgrading pip, installing the development group, and installing the editable project require a configured package index or a local cache/wheelhouse containing all required distributions.
- The selected Python interpreter must satisfy the project's Python requirement (`>=3.11`).
- The `pip install --group dev` command reads `[dependency-groups].dev` from `pyproject.toml` in the current working directory by default. Run it from the repository root unless an explicit alternative group-file path is supplied.
- The selected virtual environment must not be overwritten or recreated automatically.

#### Fail-Closed Virtual-Environment Rule

Never automatically overwrite, recreate, or delete an existing path selected for `VENV_DIR` / `$VenvDir`.

When the selected path already exists, execution must stop unless the operator:

1. Inspects the existing path.
2. Explicitly opts into reusing it.
3. Confirms that it is a directory.
4. Confirms that `pyvenv.cfg` exists.
5. Confirms that its platform-specific Python executable exists.
6. Verifies virtual-environment isolation using `sys.prefix != sys.base_prefix`.

If the existing path is unsuitable, the operator may select another unused path. The original path must remain unchanged.

#### Windows PowerShell

**Step 1 — Virtual-environment validation or creation and initial pip inspection**

Run from the repository root, where `pyproject.toml` resides. Confirm that the selected Python interpreter satisfies the project requirement (`>=3.11`).

```powershell
# Run from the repository root.
$VenvDir = Join-Path (Get-Location) ".venv"

# Explicit opt-in before reusing an existing environment.
# Set to $true only after inspecting and approving the environment.
$ReuseExistingVenv = $false

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvConfig = Join-Path $VenvDir "pyvenv.cfg"

if (Test-Path -LiteralPath $VenvDir) {
    if (-not $ReuseExistingVenv) {
        throw "The selected virtual-environment path already exists. Inspect it and explicitly approve reuse, or select another unused path."
    }
}
else {
    python -m venv $VenvDir

    if ($LASTEXITCODE -ne 0) {
        throw "Virtual-environment creation failed."
    }
}

# Validate the selected environment after either creation or reuse.
if (
    -not (Test-Path -LiteralPath $VenvDir -PathType Container) -or
    -not (Test-Path -LiteralPath $VenvConfig -PathType Leaf) -or
    -not (Test-Path -LiteralPath $VenvPython -PathType Leaf)
) {
    throw "The selected path does not satisfy the virtual-environment structure requirements."
}

# Verify that the interpreter is running inside a virtual environment.
& $VenvPython -c 'import sys; raise SystemExit(0 if sys.prefix != sys.base_prefix else 1)'

if ($LASTEXITCODE -ne 0) {
    throw "The selected interpreter did not validate as a virtual environment."
}

# Inspect interpreter and pip.
& $VenvPython --version

if ($LASTEXITCODE -ne 0) {
    throw "Unable to verify the virtual-environment Python interpreter."
}

# Enforce the project's minimum Python version using the selected interpreter.
& $VenvPython -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'

if ($LASTEXITCODE -ne 0) {
    throw "The selected interpreter does not satisfy the required Python >= 3.11."
}

& $VenvPython -m pip --version

if ($LASTEXITCODE -ne 0) {
    throw "pip is unavailable in the selected virtual environment."
}
```

**Step 2 — Optional manual pip upgrade**

Inspect the pip version printed in Step 1.

- If it already satisfies `>=25.1`, skip the upgrade command entirely.
- If it is below `25.1`, execute the optional upgrade below.
- After upgrading, verify the new version and stop if it remains below the required minimum.

```powershell
# OPTIONAL MANUAL STEP:
# Execute ONLY if Step 1 reported pip < 25.1.
& $VenvPython -m pip install --upgrade "pip>=25.1"

if ($LASTEXITCODE -ne 0) {
    throw "The pip upgrade failed."
}

# Verify the updated version.
& $VenvPython -m pip --version

if ($LASTEXITCODE -ne 0) {
    throw "Unable to verify the upgraded pip version."
}
```

This is a manually conditional operation. It is not part of the mandatory installation sequence.

**Step 3 — Mandatory development-group and editable installation**

Proceed only after confirming that the selected environment has pip `>=25.1`.

Execute from the repository root:

```powershell
& $VenvPython -m pip install --group dev

if ($LASTEXITCODE -ne 0) {
    throw "Development dependency-group installation failed."
}

& $VenvPython -m pip install -e .

if ($LASTEXITCODE -ne 0) {
    throw "Editable project installation failed."
}
```

Both installations require an available package index or a local cache/wheelhouse containing the necessary distributions.

#### Linux/macOS (POSIX)

**Step 1 — Virtual-environment validation or creation and initial pip inspection**

Run from the repository root, where `pyproject.toml` resides. Confirm that the selected Python interpreter satisfies the project requirement (`>=3.11`).

```bash
# Run from the repository root.
VENV_DIR="${VENV_DIR:-.venv}"

# Explicit opt-in before reusing an existing environment.
# Set to 1 only after inspecting and approving the environment.
REUSE_EXISTING_VENV="${REUSE_EXISTING_VENV:-0}"

if [ -e "$VENV_DIR" ] || [ -L "$VENV_DIR" ]; then
    if [ "$REUSE_EXISTING_VENV" != "1" ]; then
        echo "The selected virtual-environment path already exists." >&2
        echo "Inspect it and explicitly approve reuse, or select another unused path." >&2
        exit 1
    fi
else
    python3 -m venv "$VENV_DIR" || {
        echo "Virtual-environment creation failed." >&2
        exit 1
    }
fi

VENV_PYTHON="$VENV_DIR/bin/python"

# Validate the selected environment after either creation or reuse.
if [ ! -d "$VENV_DIR" ] ||
   [ ! -f "$VENV_DIR/pyvenv.cfg" ] ||
   [ ! -x "$VENV_PYTHON" ]; then
    echo "The selected path does not satisfy the virtual-environment structure requirements." >&2
    exit 1
fi

# Verify that the interpreter is running inside a virtual environment.
"$VENV_PYTHON" -c 'import sys; raise SystemExit(0 if sys.prefix != sys.base_prefix else 1)' || {
    echo "The selected interpreter did not validate as a virtual environment." >&2
    exit 1
}

# Inspect interpreter and pip.
"$VENV_PYTHON" --version || {
    echo "Unable to verify the virtual-environment Python interpreter." >&2
    exit 1
}

# Enforce the project's minimum Python version using the selected interpreter.
"$VENV_PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' || {
    echo "The selected interpreter does not satisfy the required Python >= 3.11." >&2
    exit 1
}

"$VENV_PYTHON" -m pip --version || {
    echo "pip is unavailable in the selected virtual environment." >&2
    exit 1
}
```

**Step 2 — Optional manual pip upgrade**

Inspect the pip version printed in Step 1.

- If it already satisfies `>=25.1`, skip the upgrade command entirely.
- If it is below `25.1`, execute the optional upgrade below.
- After upgrading, verify the new version and stop if it remains below the required minimum.

```bash
# OPTIONAL MANUAL STEP:
# Execute ONLY if Step 1 reported pip < 25.1.
"$VENV_PYTHON" -m pip install --upgrade "pip>=25.1" || {
    echo "The pip upgrade failed." >&2
    exit 1
}

# Verify the updated version.
"$VENV_PYTHON" -m pip --version || {
    echo "Unable to verify the upgraded pip version." >&2
    exit 1
}
```

This is a manually conditional operation. It is not part of the mandatory installation sequence.

**Step 3 — Mandatory development-group and editable installation**

Proceed only after confirming that the selected environment has pip `>=25.1`.

Execute from the repository root:

```bash
"$VENV_PYTHON" -m pip install --group dev || {
    echo "Development dependency-group installation failed." >&2
    exit 1
}

"$VENV_PYTHON" -m pip install -e . || {
    echo "Editable project installation failed." >&2
    exit 1
}
```

Both installations require an available package index or a local cache/wheelhouse containing the necessary distributions.

## Implementation Implications
* Configured in `TC-001` (`pyproject.toml`).

## References
* `AGENTS.md` §4 (Phase-Aware Quality Gates)
* `docs/TESTING.md`
* UV locking and synchronization: `https://docs.astral.sh/uv/concepts/projects/sync/`
* UV project layout and lockfiles: `https://docs.astral.sh/uv/concepts/projects/layout/`

## Amendment History

* **2026-12-13 — Owner-Authorized Amendment (`A-01 Option B`, `[OWNER-APPROVED]`):** Formalized the seven development and quality-assurance tools already identified in this ADR (`ruff`, `mypy`, `pytest`, `pytest-cov`, `hypothesis`, `build`, and `twine`) under PEP 735 `[dependency-groups].dev`, replacing the ADR's former statement that scoped these tools under `[project.optional-dependencies] dev`. The original ADR identified the tools by responsibility but did not define a TOML dependency list or specify version constraints; no version constraints were inferred or invented. Retained `uv sync --dev` and `uv run ...` as the primary workflow and replaced the obsolete `python -m pip install -e ".[dev]"` fallback with the non-UV pip `>=25.1` dependency-group workflow (`python -m pip install --group dev` followed by `python -m pip install -e .`). Original `Accepted` status and acceptance history preserved. This Amendment History entry is the canonical repository record of the project owner's authorization of A-01 Option B on 2026-12-13. No duplicate authorization record is required in the CP-02 risk and decision register.
