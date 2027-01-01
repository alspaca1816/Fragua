"""AC-TEST-03 — real OS subprocess conformance for streams, LF, pipe, exits."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from cliforge.testing import (
    StreamHarness,
    assert_clean_error_streams,
    assert_discovery_document,
    assert_json_error,
    assert_json_result,
    assert_no_raw_ansi,
)

SRC = Path(__file__).resolve().parents[1] / "src"

CHILD_SCRIPT = '''\
import os
import sys
import typer
from pydantic import BaseModel
import cliforge
from cliforge import CLIForge, ConfirmationSpec, ExecutionConfig, OutputContract

MARKER = os.environ.get("CLIFORGE_SUBPROCESS_MARKER")


class DeployResult(BaseModel):
    service: str
    replicas: int
    status: str


app = typer.Typer(rich_markup_mode=None)
forge = CLIForge(app, config=ExecutionConfig())


@app.command()
def status(service: str) -> None:
    """Check service status."""
    if MARKER:
        with open(MARKER, "w", encoding="utf-8") as handle:
            handle.write("called")
    typer.echo(f"Service {service}: healthy")


@forge.command(
    output_model=DeployResult,
    confirmation=ConfirmationSpec(prompt="Deploy service to production?"),
)
def deploy(service: str, replicas: int = 2) -> DeployResult:
    """Deploy a service."""
    if MARKER:
        with open(MARKER, "w", encoding="utf-8") as handle:
            handle.write("called")
    return DeployResult(service=service, replicas=replicas, status="deployed")


@forge.command(output_model=DeployResult)
def bulk() -> DeployResult:
    """Produce a large bounded stdout stream for real pipe closure."""
    for _ in range(8192):
        sys.stdout.write("x" * 1024)
        sys.stdout.flush()
    return DeployResult(service="bulk", replicas=1, status="deployed")


if __name__ == "__main__":
    app()
'''


def _env(marker: Path | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("CLIFORGE_SUBPROCESS_MARKER", None)
    if marker is not None:
        env["CLIFORGE_SUBPROCESS_MARKER"] = str(marker)
    return env


def _harness_from(stdout: bytes, stderr: bytes) -> StreamHarness:
    harness = StreamHarness()
    harness.streams.stdout.write(stdout.decode("utf-8"))
    harness.streams.stderr.write(stderr.decode("utf-8"))
    return harness


@pytest.fixture()
def child_script(tmp_path: Path) -> Path:
    script = tmp_path / "child_cli.py"
    script.write_text(CHILD_SCRIPT, encoding="utf-8")
    return script


def _run(
    script: Path, *args: str, marker: Path | None = None
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-B", str(script), *args],
        input=b"",
        capture_output=True,
        env=_env(marker),
        cwd=script.parent,
        check=False,
        timeout=60,
    )


def test_child_imports_local_source_and_canonical_result(child_script: Path) -> None:
    result = _run(child_script, "deploy", "billing-api", "--yes", "--output", "json")
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    assert result.stdout.endswith(b"\n") and b"\r" not in result.stdout
    assert_no_raw_ansi(result.stdout)
    envelope = assert_json_result(result.stdout, command="deploy")
    assert envelope["data"] == {
        "replicas": 2,
        "service": "billing-api",
        "status": "deployed",
    }
    assert b"Traceback" not in result.stdout and b"Traceback" not in result.stderr


def test_child_structured_error_stderr_and_empty_stdout(child_script: Path) -> None:
    result = _run(child_script, "deploy", "billing-api")
    assert result.returncode == 4, result.stderr
    assert result.stdout == b""
    assert b"\r" not in result.stderr
    assert b"Traceback" not in result.stderr
    envelope = assert_clean_error_streams(_harness_from(result.stdout, result.stderr))
    assert envelope["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert envelope["error"]["exit_code"] == 4


def test_child_legacy_json_rejection_and_human_mode(child_script: Path) -> None:
    rejected = _run(child_script, "status", "api", "--output", "json")
    assert rejected.returncode == 6, rejected.stderr
    assert rejected.stdout == b""
    assert b"Traceback" not in rejected.stderr
    assert assert_json_error(
        rejected.stderr, code="UNSUPPORTED_OUTPUT_FORMAT", exit_code=6
    )

    human = _run(child_script, "status", "api", "--output", "auto")
    assert human.returncode == 0, human.stderr
    assert human.stderr == b""
    assert human.stdout.endswith(b"\n") and b"\r" not in human.stdout
    assert b"Service api: healthy" in human.stdout


def test_child_discovery_no_callback_execution(
    child_script: Path, tmp_path: Path
) -> None:
    marker = tmp_path / "marker.txt"
    result = _run(
        child_script, "--cliforge-discover", "--output", "human", marker=marker
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.endswith(b"\n") and b"\r" not in result.stdout
    assert assert_discovery_document(result.stdout)["kind"] == "discovery"
    assert not marker.exists()


def test_child_real_pipe_closed_by_consumer(child_script: Path, tmp_path: Path) -> None:
    env = _env()
    with subprocess.Popen(
        [sys.executable, "-B", str(child_script), "bulk"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        cwd=tmp_path,
    ) as process:
        assert process.stdin is not None
        assert process.stdout is not None and process.stderr is not None
        process.stdin.close()
        try:
            chunk = process.stdout.read(16)
            assert chunk
        finally:
            process.stdout.close()
        stderr_bytes = process.stderr.read()
        process.stderr.close()
        process.wait(timeout=60)
    # G4-B: the original EPIPE reaches Typer's native _main handler,
    # which installs PacifyFlushWrapper and exits 1 without a shutdown
    # BrokenPipe diagnostic (reconciles the Gate B allowlist, which
    # permitted the pre-G4-B finalization diagnostic at rc 120).
    assert process.returncode == 1
    assert b"Traceback" not in stderr_bytes
    assert b'"kind":"error"' not in stderr_bytes
    assert stderr_bytes == b""


def test_child_temp_confinement(child_script: Path, tmp_path: Path) -> None:
    before = set(tmp_path.iterdir())
    result = _run(child_script, "deploy", "svc", "--yes")
    after = set(tmp_path.iterdir())
    assert after == before
    assert result.returncode == 0, result.stderr
    assert_no_raw_ansi(result.stdout)
