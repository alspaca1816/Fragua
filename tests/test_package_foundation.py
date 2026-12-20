"""Package foundation and import-isolation tests for TC-001."""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import tomllib
from importlib import metadata
from pathlib import Path
from typing import Any

import pytest

import cliforge

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_RUNTIME_DEPENDENCIES = [
    "pydantic>=2.5.3,<3.0.0",
    "typer>=0.29.2,<1.0.0",
]
EXPECTED_DEV_DEPENDENCIES = [
    "ruff",
    "mypy",
    "pytest",
    "pytest-cov",
    "hypothesis",
    "build",
    "twine",
]


def _load_pyproject() -> dict[str, Any]:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def _requirement_name(requirement: str) -> str:
    return re.split(r"[<>=!~\[\];\s]", requirement, maxsplit=1)[0].lower()


def test_project_metadata() -> None:
    data = _load_pyproject()
    project = data["project"]

    assert project["name"] == "cliforge"
    assert project["requires-python"] == ">=3.11"
    assert data["build-system"]["build-backend"] == "hatchling.build"

    dependencies = project["dependencies"]
    assert dependencies == EXPECTED_RUNTIME_DEPENDENCIES
    runtime_names = {_requirement_name(item) for item in dependencies}
    assert runtime_names == {"pydantic", "typer"}
    assert "click" not in runtime_names
    assert "scripts" not in project

    dev_dependencies = data["dependency-groups"]["dev"]
    assert dev_dependencies == EXPECTED_DEV_DEPENDENCIES
    assert "uv" not in dev_dependencies
    assert set(dev_dependencies).isdisjoint(runtime_names)
    assert "dev" not in project.get("optional-dependencies", {})
    assert metadata.version("cliforge") == "0.1.0"


def test_package_structure() -> None:
    from cliforge._version import __version__ as version_module_value

    assert (ROOT / "src/cliforge/py.typed").is_file()
    assert version_module_value == "0.1.0"
    assert cliforge.__version__ == "0.1.0"
    assert cliforge.__all__ == ["__version__"]
    assert hasattr(cliforge, "__getattr__")


def test_unknown_attribute_uses_module_getattr() -> None:
    missing_attribute = "missing_lazy_export"

    with pytest.raises(AttributeError):
        getattr(cliforge, missing_attribute)


def test_root_import_isolation_in_fresh_subprocess() -> None:
    code = """
import sys
import cliforge
import cliforge.adapters

assert cliforge.__version__ == "0.1.0"
assert cliforge.__all__ == ["__version__"]
assert hasattr(cliforge, "__getattr__")
assert "typer" not in sys.modules
assert "click" not in sys.modules
"""
    with tempfile.TemporaryDirectory() as temporary_directory:
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=temporary_directory,
            capture_output=True,
            check=False,
            text=True,
        )

    assert result.returncode == 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
