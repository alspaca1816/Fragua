"""Reference Typer integration example for CLIForge.

Every command in this example is a harmless local simulation. It performs no
network operations, file writes, deletions, credential access, or external
calls. The example demonstrates legacy human-only commands, Pydantic output
contracts, confirmation gating, structured errors, and non-executing command
discovery through CLIForge's public API.
"""

from __future__ import annotations

from typing import NoReturn

import typer
from pydantic import BaseModel

import cliforge
from cliforge import CLIForge, CLIForgeError, ConfirmationSpec

APP_NAME = "task-runner"
APP_HELP = "Harmless task-runner demonstration for the CLIForge integration API."


class TaskPlan(BaseModel):
    """Structured result returned by the plan command."""

    task: str
    priority: str = "normal"
    status: str = "planned"


class TaskRun(BaseModel):
    """Structured result returned by the simulated run command."""

    task: str
    status: str
    simulated: bool = True


def format_legacy_status(service: str) -> str:
    """Format the legacy human-only status line."""
    return f"Service {service}: ready (simulated)"


def build_task_plan(task: str, priority: str) -> TaskPlan:
    """Build a deterministic task plan without side effects."""
    return TaskPlan(task=task, priority=priority, status="planned")


def simulate_task(task: str) -> TaskRun:
    """Return a simulated task result without external side effects."""
    return TaskRun(task=task, status="simulated-complete", simulated=True)


def raise_demo_error(task: str) -> NoReturn:
    """Raise a deterministic domain error for the structured-error demo."""
    raise CLIForgeError(
        f"Simulated failure for task '{task}'.",
        details={"simulated": True, "task": task},
    )


app = typer.Typer(name=APP_NAME, help=APP_HELP, rich_markup_mode=None)
forge = CLIForge(app, version=cliforge.__version__)


@app.command()
def status(
    service: str = typer.Argument(..., help="Service name to report."),
) -> None:
    """Show a legacy human-only Typer command."""
    typer.echo(format_legacy_status(service))


@forge.command(output_model=TaskPlan)
def plan(
    task: str = typer.Argument(..., help="Task name to plan."),
    priority: str = typer.Option("normal", "--priority", help="Priority label."),
) -> TaskPlan:
    """Build a structured task plan."""
    return build_task_plan(task, priority)


@forge.command(
    output_model=TaskRun,
    confirmation=ConfirmationSpec(prompt="Run simulated task?"),
)
def run(
    task: str = typer.Argument(..., help="Task name to simulate."),
) -> TaskRun:
    """Run a harmless simulated task after explicit confirmation."""
    return simulate_task(task)


@forge.command(output_model=TaskPlan)
def fail(
    task: str = typer.Argument("demo", help="Task name for the simulated failure."),
) -> TaskPlan:
    """Raise a deterministic domain error (structured error demonstration)."""
    raise_demo_error(task)


if __name__ == "__main__":
    app()
