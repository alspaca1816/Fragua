"""Checkpoint-aware documentation consistency and defect triage (D-CP05-2/D-CP05-3)."""

from __future__ import annotations

import ast
import inspect
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import cliforge
from cliforge import testing
from cliforge.errors import ErrorCode
from cliforge.exit_codes import ExitCode

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ADR = ROOT / "adr"
CLOSURE = ROOT / "cp-04" / "CP-04-CLOSURE-RECORD.md"

EXPECTED_45 = frozenset(
    [f"AC-PKG-{n:02d}" for n in range(1, 5)]
    + [f"AC-CORE-{n:02d}" for n in range(1, 6)]
    + [f"AC-OUT-{n:02d}" for n in range(1, 8)]
    + [f"AC-ERR-{n:02d}" for n in range(1, 7)]
    + [f"AC-CONF-{n:02d}" for n in range(1, 6)]
    + [f"AC-TYPER-{n:02d}" for n in range(1, 6)]
    + [f"AC-DISC-{n:02d}" for n in range(1, 6)]
    + [f"AC-TEST-{n:02d}" for n in range(1, 5)]
    + [f"AC-DIST-{n:02d}" for n in range(1, 5)]
)
assert len(EXPECTED_45) == 45

SIX_EXPORTS = (
    "StreamHarness",
    "assert_clean_error_streams",
    "assert_discovery_document",
    "assert_json_error",
    "assert_json_result",
    "assert_no_raw_ansi",
)
RATIFIED_SIGNATURES = {
    "StreamHarness.__init__": ["self", "stdin", "stdout", "stderr"],
    "assert_clean_error_streams": ["harness", "allow_legacy_stdout"],
    "assert_discovery_document": ["payload", "application_name"],
    "assert_json_error": [
        "payload",
        "code",
        "exit_code",
        "command",
        "verify_exit_code_mapping",
    ],
    "assert_json_result": ["payload", "command"],
    "assert_no_raw_ansi": ["payload", "allow_ansi_sequences"],
}
CP04_TC_OWNERS = ("TC-002", "TC-003", "TC-004", "TC-005", "TC-007")
CP04_ACCEPTED = (
    tuple(f"AC-CORE-{n:02d}" for n in range(1, 6))
    + tuple(f"AC-OUT-{n:02d}" for n in range(1, 8))
    + tuple(f"AC-ERR-{n:02d}" for n in range(1, 7))
    + tuple(f"AC-CONF-{n:02d}" for n in range(1, 6))
    + tuple(f"AC-TYPER-{n:02d}" for n in range(1, 6))
    + tuple(f"AC-DISC-{n:02d}" for n in range(1, 6))
)
CP05_TESTS = tuple(f"AC-TEST-{n:02d}" for n in range(1, 5))
CP06_DIST = tuple(f"AC-DIST-{n:02d}" for n in range(1, 5))
CP05_FILES = (
    "src/cliforge/testing.py",
    "tests/test_conformance.py",
    "tests/test_determinism_properties.py",
    "tests/test_subprocess.py",
    "tests/test_architecture_boundaries.py",
    "tests/test_docs_consistency.py",
)


class CheckpointRow(NamedTuple):
    criterion: str
    part: str
    checkpoint: str
    status: str
    owners: tuple[str, ...]


def _allocation_rows() -> tuple[CheckpointRow, ...]:
    rows: list[CheckpointRow] = [
        CheckpointRow("AC-PKG-01", "full", "CP-03", "ACCEPTED", ("TC-001",)),
        CheckpointRow("AC-PKG-02", "root-import", "CP-03", "ACCEPTED", ("TC-001",)),
        CheckpointRow(
            "AC-PKG-02", "clean-environment-install", "CP-06", "DEFERRED", ("TC-009",)
        ),
        CheckpointRow("AC-PKG-03", "a", "CP-03", "ACCEPTED", ("TC-001",)),
        CheckpointRow("AC-PKG-03", "b", "CP-04", "ACCEPTED", CP04_TC_OWNERS),
        CheckpointRow("AC-PKG-03", "c", "CP-05", "IMPLEMENTED", ("TC-008",)),
        CheckpointRow("AC-PKG-04", "CP-03 Phase 1", "CP-03", "ACCEPTED", ("TC-001",)),
        CheckpointRow(
            "AC-PKG-04", "CP-04 Phase 1", "CP-04", "ACCEPTED", CP04_TC_OWNERS
        ),
        CheckpointRow(
            "AC-PKG-04", "CP-05 Phase 1", "CP-05", "IMPLEMENTED", ("TC-008",)
        ),
        CheckpointRow("AC-PKG-04", "CP-06 Phase 2", "CP-06", "DEFERRED", ("TC-009",)),
    ]
    for criterion in CP04_ACCEPTED:
        owner = (
            "TC-002"
            if criterion.startswith("AC-CORE-")
            else ("TC-007" if criterion.startswith("AC-DISC-") else "TC-006")
        )
        rows.append(CheckpointRow(criterion, "full", "CP-04", "ACCEPTED", (owner,)))
    for criterion in CP05_TESTS:
        rows.append(
            CheckpointRow(criterion, "full", "CP-05", "IMPLEMENTED", ("TC-008",))
        )
    for criterion in CP06_DIST:
        rows.append(CheckpointRow(criterion, "full", "CP-06", "DEFERRED", ("TC-009",)))
    return tuple(rows)


ALLOCATION = _allocation_rows()


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _cp05_evidence_present() -> bool:
    if not all((ROOT / path).is_file() for path in CP05_FILES):
        return False
    if len(cliforge.__all__) != 42 or not all(
        name in cliforge.__all__ for name in SIX_EXPORTS
    ):
        return False
    return testing.__all__ == list(SIX_EXPORTS)


# ---------------------------------------------------------------------------
# T1 — exact 45-identifier registry
# ---------------------------------------------------------------------------


def test_t1_exact_45_criteria_and_staged_subparts() -> None:
    text = _read(DOCS / "ACCEPTANCE_CRITERIA.md")
    found = set(re.findall(r"\bAC-[A-Z]+-\d{2}\b", text))
    assert found == EXPECTED_45
    assert len(found) == 45
    for part in ("AC-PKG-03a", "AC-PKG-03b", "AC-PKG-03c"):
        assert part in text


# ---------------------------------------------------------------------------
# T2 — checkpoint allocation and status
# ---------------------------------------------------------------------------


def test_t2_checkpoint_allocation_status_and_decompositions() -> None:
    assert {row.criterion for row in ALLOCATION} == EXPECTED_45
    assert {row.status for row in ALLOCATION} == {"ACCEPTED", "IMPLEMENTED", "DEFERRED"}
    assert all(
        row.checkpoint in {"CP-03", "CP-04", "CP-05", "CP-06"} for row in ALLOCATION
    )
    assert all(row.owners for row in ALLOCATION)

    pkg02 = [row for row in ALLOCATION if row.criterion == "AC-PKG-02"]
    assert [(row.part, row.checkpoint, row.status) for row in pkg02] == [
        ("root-import", "CP-03", "ACCEPTED"),
        ("clean-environment-install", "CP-06", "DEFERRED"),
    ]
    pkg03 = [row for row in ALLOCATION if row.criterion == "AC-PKG-03"]
    assert [(row.part, row.checkpoint, row.owners) for row in pkg03] == [
        ("a", "CP-03", ("TC-001",)),
        ("b", "CP-04", CP04_TC_OWNERS),
        ("c", "CP-05", ("TC-008",)),
    ]
    pkg04 = [row for row in ALLOCATION if row.criterion == "AC-PKG-04"]
    assert [row.part for row in pkg04] == [
        "CP-03 Phase 1",
        "CP-04 Phase 1",
        "CP-05 Phase 1",
        "CP-06 Phase 2",
    ]
    assert [row.checkpoint for row in pkg04] == ["CP-03", "CP-04", "CP-05", "CP-06"]

    assert all(
        row.status == "DEFERRED" for row in ALLOCATION if row.checkpoint == "CP-06"
    )
    assert all(
        row.status == "ACCEPTED"
        for row in ALLOCATION
        if row.checkpoint in {"CP-03", "CP-04"}
    )
    assert _cp05_evidence_present()
    assert all(
        row.status == "IMPLEMENTED" for row in ALLOCATION if row.checkpoint == "CP-05"
    )


def test_t2_acceptance_criteria_doc_checkpoint_annotations() -> None:
    text = _read(DOCS / "ACCEPTANCE_CRITERIA.md")
    assert "AC-PKG-03a` (`CP-03` / `TC-001`)" in text
    assert (
        "AC-PKG-03b` (`CP-04` / `TC-002`, `TC-003`, `TC-004`, `TC-005`, `TC-007`)"
        in text
    )
    assert "AC-PKG-03c` (`CP-05` / `TC-008`)" in text
    assert "`AC-TEST-01`..`04` & `AC-DIST-01`..`04` — `TC-008`, `TC-009`" in text


# ---------------------------------------------------------------------------
# T3 — protocol constants
# ---------------------------------------------------------------------------


def test_t3_protocol_constants_cross_check() -> None:
    protocol = _read(DOCS / "CLI_PROTOCOL.md")
    rows: dict[str, tuple[str, int]] = {}
    for line in protocol.splitlines():
        match = re.match(
            r'^\|\s*`([A-Z_]+)`\s*\|\s*`"([a-z]+)"`\s*\|\s*`?(\d+)`?',
            line,
        )
        if match:
            rows[match.group(1)] = (match.group(2), int(match.group(3)))
    assert set(rows) == {code.value for code in ErrorCode}
    assert len(rows) == 10
    assert len({category for category, _ in rows.values()}) == 8
    assert all(
        exit_code.value in {value for _, value in rows.values()}
        for exit_code in ExitCode
        if exit_code.value != 0
    )
    assert "`1` (or host `N`)" in protocol
    assert 'protocol_version: "1.0"' in protocol
    assert testing._SUPPORTED_PROTOCOL_VERSION == "1.0"

    error_source = _read(ROOT / "src" / "cliforge" / "errors.py")
    category_match = re.search(r"_Category = Literal\[(.*?)\]", error_source, re.DOTALL)
    assert category_match is not None
    literal_categories = set(re.findall(r'"([a-z]+)"', category_match.group(1)))
    assert len(literal_categories) == 8
    assert literal_categories == {category for category, _ in rows.values()}

    adr = _read(ADR / "ADR-0006-stable-exit-code-registry-and-host-interoperability.md")
    adr_exit = {
        int(n): name
        for n, name in re.findall(r"^\* `(\d+)`: `([A-Z_]+)`", adr, re.MULTILINE)
    }
    assert len(adr_exit) == 9
    assert adr_exit == {int(exit_code): exit_code.name for exit_code in ExitCode}


# ---------------------------------------------------------------------------
# T4 — architecture and public API references
# ---------------------------------------------------------------------------


def _module_responsibility_bullets() -> list[tuple[str, str]]:
    text = _read(DOCS / "ARCHITECTURE.md")
    section = text.split("### Module Responsibilities", 1)[1].split("\n## ", 1)[0]
    bullets: list[tuple[str, str]] = []
    for line in section.splitlines():
        if line.startswith("* `"):
            module, _, description = line[2:].lstrip("`").partition("`:")
            bullets.append((module, description))
    return bullets


def test_t4_architecture_module_responsibility_references() -> None:
    bullets = _module_responsibility_bullets()
    assert len(bullets) == 8
    expected_modules = {
        "cliforge.core",
        "cliforge.output",
        "cliforge.errors",
        "cliforge.exit_codes",
        "cliforge.confirmation",
        "cliforge.discovery",
        "cliforge.adapters.typer",
        "cliforge.testing",
    }
    assert {module for module, _ in bullets} == expected_modules

    external_names = {"BaseModel", "BrokenPipeError", "StrEnum", "IntEnum"}
    testing_description = dict(bullets)["cliforge.testing"]
    assert "`StreamHarness`" in testing_description
    for module, description in bullets:
        imported = __import__(module, fromlist=["*"])
        for token in re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", description):
            if not token[0].isupper() or token in external_names:
                continue
            assert hasattr(imported, token) or token in cliforge.__all__, (
                f"ARCHITECTURE.md {module}: undocumented symbol {token!r}"
            )


def test_t4_public_testing_exports_and_import_classification() -> None:
    plan = _read(DOCS / "IMPLEMENTATION_PLAN.md")
    tc008_line = next(line for line in plan.splitlines() if "**`TC-008`" in line)
    documented = tuple(re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", tc008_line))
    assert len(documented) == 6 and set(documented) == set(SIX_EXPORTS)
    assert testing.__all__ == list(SIX_EXPORTS)
    assert all(name in cliforge.__all__ for name in SIX_EXPORTS)
    assert len(cliforge.__all__) == 42
    names = cliforge.__all__
    upper = [name for name in names[1:] if name[0].isupper()]
    lower = [name for name in names[1:] if not name[0].isupper()]
    assert names == ["__version__"] + sorted(upper) + sorted(lower)
    assert cliforge._LAZY_EXPORTS == {
        "CLIForge": "cliforge.adapters.typer:CLIForge",
        "CLIForgeConfigurationError": "cliforge.adapters.typer:CLIForgeConfigurationError",
        "adapt_typer": "cliforge.adapters.typer:adapt_typer",
    }
    for key, signature in RATIFIED_SIGNATURES.items():
        obj = (
            testing.StreamHarness.__init__
            if key.endswith(".__init__")
            else getattr(testing, key)
        )
        assert list(inspect.signature(obj).parameters) == signature

    script = (
        "import sys\n"
        f"sys.path.insert(0, {str(ROOT / 'src')!r})\n"
        "import cliforge\n"
        "import cliforge.testing\n"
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


# ---------------------------------------------------------------------------
# T5 — known-exception change detection (affirmative, disposition-linked)
# ---------------------------------------------------------------------------


def test_t5_e1_f_r1_03_d9_sorting_wording_pinned() -> None:
    assert "`global_options[]` (sorted by `name`)" in _read(
        DOCS / "ACCEPTANCE_CRITERIA.md"
    )
    assert "global_options sorted by name" in _read(DOCS / "ARCHITECTURE.md")
    assert "sorting `global_options[]` lexicographically by `name`" in _read(
        ADR / "ADR-0008-non-executing-command-discovery-and-secret-redaction.md"
    )
    assert "sorted `global_options`" in _read(DOCS / "REQUIREMENTS.md")
    assert testing._GLOBAL_OPTION_NAMES == ["output", "yes", "cliforge_discover"]


def test_t5_e2_d10_get_command_documentation_pinned() -> None:
    assert "typer.main.get_command(app)" in _read(DOCS / "ARCHITECTURE.md")
    assert "typer.main.get_command(app)" in _read(
        ADR / "ADR-0008-non-executing-command-discovery-and-secret-redaction.md"
    )
    discovery_source = _read(ROOT / "src" / "cliforge" / "discovery.py")
    assert "from typer.main import get_group" in discovery_source
    tree = ast.parse(discovery_source)
    assert not any(
        (isinstance(node, ast.Attribute) and node.attr == "get_command")
        or (
            isinstance(node, ast.ImportFrom)
            and any(alias.name == "get_command" for alias in node.names)
        )
        for node in ast.walk(tree)
    )


def test_t5_e3_f_07_d5_deferral_pinned() -> None:
    closure = _read(CLOSURE)
    assert "`F-07` deferred under D-5" in closure
    assert (
        "| `F-07` (TC-006 docs `name`/`version` discrepancy) | Deferred under D-5; not remediated in this closure | No |"
        in closure
    )


def test_t5_e4_f_r2_01_loose_error_assertion_pinned() -> None:
    assert (
        'assert payload["error"]["code"] in {"USAGE_ERROR", "VALIDATION_ERROR"}'
        in _read(ROOT / "tests" / "test_discovery.py")
    )


# ---------------------------------------------------------------------------
# T6 — recorded defect triage
# ---------------------------------------------------------------------------


def test_t6_recorded_defect_triage_and_archival_gap() -> None:
    closure = _read(CLOSURE)
    assert (
        "R2 independent verification verdict `APPROVED` (0 BLOCKER, 0 MAJOR, 0 MINOR, 4 INFORMATIONAL; `F-07` deferred under D-5)"
        in closure
    )
    assert (
        "independent verification verdict `APPROVED WITH FINDINGS` (0 BLOCKER, 0 MAJOR, 0 MINOR, 1 INFORMATIONAL `F-R2-01`)"
        in closure
    )
    section = closure.split("## 8. Accepted Findings and Retained Residuals", 1)[
        1
    ].split("## 9. Deferred Work", 1)[0]
    finding_rows = [line for line in section.splitlines() if line.startswith("| `")]
    assert len(finding_rows) >= 7
    assert all(line.rstrip().endswith("| No |") for line in finding_rows)
    assert "**`NOT VERIFIED`**" in closure
    assert "CP-03" in closure and "CP-04" in closure


# ---------------------------------------------------------------------------
# T7 — AST self-policing of this test module
# ---------------------------------------------------------------------------


def test_t7_self_policing_ast_no_exclusions() -> None:
    tree = ast.parse(_read(Path(__file__)))
    prohibited_attrs = {"skip", "skipif", "xfail"}
    prohibited_flags = (
        "--" + "ignore=",
        "--" + "deselect",
        "-k " + "not",
        "collect_" + "ignore",
    )
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in prohibited_attrs:
            raise AssertionError(f"unapproved exclusion attribute {node.attr!r}")
        if isinstance(node, ast.Name) and node.id in prohibited_attrs:
            raise AssertionError(f"unapproved exclusion name {node.id!r}")
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for flag in prohibited_flags:
                assert flag not in node.value, f"unapproved exclusion flag {flag!r}"
