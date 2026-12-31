"""AC-PKG-03c — comprehensive six-module core boundary regression suite."""

from __future__ import annotations

import ast
import subprocess
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
CORE_MODULES = (
    "cliforge.core",
    "cliforge.output",
    "cliforge.exit_codes",
    "cliforge.errors",
    "cliforge.confirmation",
    "cliforge.discovery",
)
CORE_FILES = tuple(
    SRC / "cliforge" / f"{name.rpartition('.')[2]}.py" for name in CORE_MODULES
)

_CONTROL_FLOW = (
    ast.If,
    ast.Try,
    ast.TryStar,
    ast.With,
    ast.AsyncWith,
    ast.For,
    ast.AsyncFor,
    ast.While,
)


def _module_level_nodes(body: Sequence[ast.stmt]) -> Iterator[ast.AST]:
    """Yield module-level nodes, including top-level control flow, not function bodies."""

    stack: list[ast.AST] = [*body]
    while stack:
        node = stack.pop()
        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
        ):
            continue
        yield node
        for child in ast.iter_child_nodes(node):
            stack += (child,)


def _import_targets(node: ast.AST) -> tuple[str, ...]:
    if isinstance(node, ast.Import):
        return tuple(alias.name for alias in node.names)
    if isinstance(node, ast.ImportFrom) and node.module:
        return (node.module,)
    return ()


def _from_import_names(node: ast.AST) -> tuple[str, ...]:
    if isinstance(node, ast.ImportFrom) and node.module == "typer":
        return tuple(alias.name for alias in node.names)
    return ()


def _assert_no_prohibited_module_imports(tree: ast.Module, label: str) -> None:
    for node in _module_level_nodes(tree.body):
        for target in _import_targets(node):
            assert target != "typer" and not target.startswith("typer."), (
                f"{label}: prohibited module-level Typer import {target!r}"
            )
            assert target != "click" and not target.startswith("click."), (
                f"{label}: prohibited module-level standalone Click import {target!r}"
            )
            assert target != "typer._click" and not target.startswith(
                "typer._click."
            ), f"{label}: prohibited private typer._click import {target!r}"
        for name in _from_import_names(node):
            assert name != "_click", f"{label}: prohibited from typer import _click"


def _assert_no_private_click_usage(tree: ast.Module, label: str) -> None:
    for node in ast.walk(tree):
        for target in _import_targets(node):
            assert not target.startswith("typer._click"), (
                f"{label}: private typer._click import {target!r}"
            )
        for name in _from_import_names(node):
            assert name != "_click", f"{label}: private typer._click from-import"
        if isinstance(node, ast.Attribute) and node.attr == "_click":
            raise AssertionError(f"{label}: direct _click attribute access")


def test_ac_pkg_03c_ast_all_six_core_modules() -> None:
    assert len(CORE_FILES) == 6
    for path in CORE_FILES:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        _assert_no_prohibited_module_imports(tree, path.name)
        _assert_no_private_click_usage(tree, path.name)


def test_ast_scanner_detects_hidden_control_flow_imports() -> None:
    hidden = ast.parse(
        "if True:\n"
        "    try:\n"
        "        import typer\n"
        "    except ImportError:\n"
        "        from click import echo\n"
        "def allowed_lazy() -> None:\n"
        "    from typer.main import get_group\n"
    )
    with pytest.raises(AssertionError, match="prohibited module-level"):
        _assert_no_prohibited_module_imports(hidden, "synthetic.py")

    private = ast.parse("def f() -> None:\n    import typer._click\n")
    with pytest.raises(AssertionError, match="private typer._click import"):
        _assert_no_private_click_usage(private, "synthetic.py")


@pytest.mark.parametrize("module", CORE_MODULES)
def test_ac_pkg_03c_isolated_subprocess_per_core_module(module: str) -> None:
    script = (
        "import sys\n"
        f"sys.path.insert(0, {str(SRC)!r})\n"
        "import cliforge\n"
        f"import {module}\n"
        "assert cliforge.__file__.startswith(" + repr(str(SRC)) + ")\n"
        "assert 'typer' not in sys.modules\n"
        "assert 'click' not in sys.modules\n"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", script],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""


def test_ac_pkg_03c_combined_whole_boundary_subprocess() -> None:
    imports = "\n".join(f"import {module}" for module in CORE_MODULES)
    script = (
        "import sys\n"
        f"sys.path.insert(0, {str(SRC)!r})\n"
        "import cliforge\n"
        f"{imports}\n"
        "import cliforge.testing\n"
        "assert cliforge.__file__.startswith(" + repr(str(SRC)) + ")\n"
        "assert 'typer' not in sys.modules\n"
        "assert 'click' not in sys.modules\n"
        "assert 'pytest' not in sys.modules\n"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", script],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
