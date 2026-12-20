"""Minimal public Typer integration smoke test."""

from __future__ import annotations

import typer
from typer.testing import CliRunner

app = typer.Typer()


@app.command()
def greet() -> None:
    """Print a fixed smoke-test message."""
    typer.echo("Hello from Typer smoke test!")


def test_typer_app_executes_single_command() -> None:
    result = CliRunner().invoke(app, [])

    assert result.exit_code == 0
    assert "Hello from Typer smoke test!" in result.output
