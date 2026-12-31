"""AC-TEST-01 / AC-TEST-04 — conformance helper contract and golden fixtures."""

from __future__ import annotations

import inspect
import io
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

import cliforge
from cliforge import testing
from cliforge.core import StreamSet
from cliforge.errors import ErrorCode, ErrorEnvelope
from cliforge.exit_codes import RESERVED_EXIT_CODES
from cliforge.testing import (
    StreamHarness,
    assert_clean_error_streams,
    assert_discovery_document,
    assert_json_error,
    assert_json_result,
    assert_no_raw_ansi,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
RESULT_KEYS = frozenset({"protocol_version", "kind", "ok", "command", "data"})
ERROR_KEYS = frozenset({"protocol_version", "kind", "ok", "error"})
ERROR_BODY_KEYS = frozenset(
    {"code", "category", "message", "exit_code", "command", "details"}
)
DISCOVERY_KEYS = frozenset(
    {"protocol_version", "kind", "application", "global_options", "commands"}
)
APPLICATION_KEYS = frozenset({"name", "version", "description"})
GLOBAL_OPTION_KEYS = frozenset({"name", "opts", "description", "default", "choices"})
COMMAND_KEYS = frozenset(
    {
        "path",
        "name",
        "description",
        "requires_confirmation",
        "confirmation_prompt",
        "supports_json",
        "supported_output_modes",
        "parameters",
        "output_contract",
    }
)
PARAMETER_KEYS = frozenset(
    {
        "name",
        "kind",
        "opts",
        "required",
        "type",
        "choices",
        "multiple",
        "description",
        "default",
        "has_default",
        "default_redacted",
    }
)
CODE_CATEGORY = {
    "USAGE_ERROR": "usage",
    "VALIDATION_ERROR": "validation",
    "USER_CANCELLED": "cancellation",
    "CONFIRMATION_REQUIRED": "confirmation",
    "OUTPUT_VALIDATION_ERROR": "output",
    "OUTPUT_SERIALIZATION_ERROR": "output",
    "UNSUPPORTED_OUTPUT_FORMAT": "unsupported",
    "COMMAND_ERROR": "execution",
    "INTERNAL_ERROR": "internal",
    "INTERRUPTED": "cancellation",
}
CODE_EXIT = {
    "USAGE_ERROR": 2,
    "VALIDATION_ERROR": 2,
    "USER_CANCELLED": 3,
    "CONFIRMATION_REQUIRED": 4,
    "OUTPUT_VALIDATION_ERROR": 5,
    "OUTPUT_SERIALIZATION_ERROR": 5,
    "UNSUPPORTED_OUTPUT_FORMAT": 6,
    "COMMAND_ERROR": 1,
    "INTERNAL_ERROR": 10,
    "INTERRUPTED": 130,
}
CATEGORIES = frozenset(CODE_CATEGORY.values())


def _canonical(value: object) -> bytes:
    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def _result(command: str = "deploy", data: dict[str, Any] | None = None) -> bytes:
    return _canonical(
        {
            "protocol_version": "1.0",
            "kind": "result",
            "ok": True,
            "command": command,
            "data": {} if data is None else data,
        }
    )


def _error(
    code: str = "USAGE_ERROR",
    *,
    exit_code: int | None = None,
    category: str | None = None,
    command: str | None = "deploy",
    details: dict[str, Any] | None = None,
    message: str = "Failure.",
) -> bytes:
    return _canonical(
        {
            "protocol_version": "1.0",
            "kind": "error",
            "ok": False,
            "error": {
                "code": code,
                "category": CODE_CATEGORY[code] if category is None else category,
                "message": message,
                "exit_code": CODE_EXIT[code] if exit_code is None else exit_code,
                "command": command,
                "details": {} if details is None else details,
            },
        }
    )


def _discovery() -> dict[str, Any]:
    return {
        "protocol_version": "1.0",
        "kind": "discovery",
        "application": {"name": "svc-ctl", "version": "1.0.0", "description": "Demo."},
        "global_options": [
            {
                "name": "output",
                "opts": ["--output"],
                "description": "Select output format mode.",
                "default": "auto",
                "choices": ["auto", "human", "json"],
            },
            {
                "name": "yes",
                "opts": ["--yes"],
                "description": "Confirm.",
                "default": False,
                "choices": None,
            },
            {
                "name": "cliforge_discover",
                "opts": ["--cliforge-discover"],
                "description": "Discover.",
                "default": False,
                "choices": None,
            },
        ],
        "commands": [
            {
                "path": "deploy",
                "name": "deploy",
                "description": "Deploy.",
                "requires_confirmation": True,
                "confirmation_prompt": "Deploy?",
                "supports_json": True,
                "supported_output_modes": ["auto", "human", "json"],
                "parameters": [
                    {
                        "name": "service",
                        "kind": "argument",
                        "opts": ["service"],
                        "required": True,
                        "type": "string",
                        "choices": None,
                        "multiple": False,
                        "description": None,
                        "default": None,
                        "has_default": False,
                        "default_redacted": False,
                    }
                ],
                "output_contract": {"model_name": "DeployResult", "json_schema": {}},
            },
            {
                "path": "status",
                "name": "status",
                "description": None,
                "kind": "group",
                "requires_confirmation": False,
                "confirmation_prompt": None,
                "supports_json": False,
                "supported_output_modes": ["auto", "human"],
                "parameters": [],
                "output_contract": None,
            },
        ],
    }


def _mutate(base: dict[str, Any], mutate: Any) -> bytes:
    mutate(base)
    return _canonical(base)


# ---------------------------------------------------------------------------
# Ratified contract cross-checks against authoritative production sources
# ---------------------------------------------------------------------------


def test_contract_constants_match_production_sources() -> None:
    assert (
        testing._SUPPORTED_PROTOCOL_VERSION
        == ErrorEnvelope.model_fields["protocol_version"].default
    )
    from cliforge import discovery as discovery_module

    assert testing._SUPPORTED_PROTOCOL_VERSION == discovery_module._PROTOCOL_VERSION
    assert testing._GLOBAL_OPTION_NAMES == [
        option["name"] for option in discovery_module._GLOBAL_OPTIONS
    ]
    assert testing._CODE_CATEGORY == CODE_CATEGORY
    assert testing._CODE_EXIT == CODE_EXIT
    assert testing._CATEGORIES == CATEGORIES
    assert testing._RESERVED_EXIT_CODES == RESERVED_EXIT_CODES
    assert testing._RESULT_KEYS == RESULT_KEYS
    assert testing._ERROR_KEYS == ERROR_KEYS
    assert testing._ERROR_BODY_KEYS == ERROR_BODY_KEYS
    assert testing._DISCOVERY_KEYS == DISCOVERY_KEYS
    assert testing._APPLICATION_KEYS == APPLICATION_KEYS
    assert testing._GLOBAL_OPTION_KEYS == GLOBAL_OPTION_KEYS
    assert testing._COMMAND_KEYS == COMMAND_KEYS
    assert testing._PARAMETER_KEYS == PARAMETER_KEYS
    assert frozenset(ErrorCode) == frozenset(CODE_CATEGORY)


def test_public_export_inventory_and_signatures() -> None:
    expected = [
        "StreamHarness",
        "assert_clean_error_streams",
        "assert_discovery_document",
        "assert_json_error",
        "assert_json_result",
        "assert_no_raw_ansi",
    ]
    assert testing.__all__ == sorted(expected)
    assert len(cliforge.__all__) == 42
    for name in expected:
        assert getattr(cliforge, name) is getattr(testing, name)

    assert list(inspect.signature(StreamHarness.__init__).parameters) == [
        "self",
        "stdin",
        "stdout",
        "stderr",
    ]
    assert list(inspect.signature(assert_json_result).parameters) == [
        "payload",
        "command",
    ]
    assert list(inspect.signature(assert_json_error).parameters) == [
        "payload",
        "code",
        "exit_code",
        "command",
        "verify_exit_code_mapping",
    ]
    assert list(inspect.signature(assert_discovery_document).parameters) == [
        "payload",
        "application_name",
    ]
    assert list(inspect.signature(assert_clean_error_streams).parameters) == [
        "harness",
        "allow_legacy_stdout",
    ]
    assert list(inspect.signature(assert_no_raw_ansi).parameters) == [
        "payload",
        "allow_ansi_sequences",
    ]


def test_production_helper_import_isolation() -> None:
    script = (
        "import sys;"
        "import cliforge.testing as t;"
        "assert 'pytest' not in sys.modules;"
        "assert 'typer' not in sys.modules;"
        "assert 'click' not in sys.modules;"
        "assert len(t.__all__) == 6"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""


# ---------------------------------------------------------------------------
# Golden fixtures — byte-for-byte (AC-TEST-04)
# ---------------------------------------------------------------------------


def test_golden_fixture_result_deploy() -> None:
    raw = (FIXTURES / "result_deploy.golden.json").read_bytes()
    assert assert_json_result(raw, command="deploy")["data"] == {
        "replicas": 3,
        "service": "billing-api",
        "status": "deployed",
    }
    assert _canonical(json.loads(raw.decode("utf-8"))) == raw
    assert_no_raw_ansi(raw)
    assert raw.endswith(b"\n") and b"\r" not in raw


@pytest.mark.parametrize(
    ("name", "code", "exit_code", "command"),
    [
        (
            "error_confirmation_required.golden.json",
            "CONFIRMATION_REQUIRED",
            4,
            "deploy",
        ),
        (
            "error_unsupported_output.golden.json",
            "UNSUPPORTED_OUTPUT_FORMAT",
            6,
            "status",
        ),
        ("error_output_validation.golden.json", "OUTPUT_VALIDATION_ERROR", 5, "deploy"),
    ],
)
def test_golden_fixture_errors(
    name: str, code: str, exit_code: int, command: str
) -> None:
    raw = (FIXTURES / name).read_bytes()
    assert (
        assert_json_error(raw, code=code, exit_code=exit_code, command=command)[
            "error"
        ]["code"]
        == code
    )
    assert _canonical(json.loads(raw.decode("utf-8"))) == raw
    assert_no_raw_ansi(raw)


def test_golden_fixture_discovery_svc_ctl() -> None:
    raw = (FIXTURES / "discovery_svc_ctl.golden.json").read_bytes()
    assert assert_discovery_document(raw, application_name="svc-ctl")
    assert _canonical(json.loads(raw.decode("utf-8"))) == raw
    assert_no_raw_ansi(raw)


def test_five_golden_fixtures_complete_and_immutable() -> None:
    names = sorted(path.name for path in FIXTURES.glob("*.golden.json"))
    assert names == [
        "discovery_svc_ctl.golden.json",
        "error_confirmation_required.golden.json",
        "error_output_validation.golden.json",
        "error_unsupported_output.golden.json",
        "result_deploy.golden.json",
    ]


# ---------------------------------------------------------------------------
# Result envelope validation
# ---------------------------------------------------------------------------


def test_assert_json_result_accepts_str_bytes_and_unicode() -> None:
    raw = _result("users create", {"name": "café", "esc": "\u001b", "n": -7})
    assert assert_json_result(raw, command="users create")["data"]["name"] == "café"
    assert assert_json_result(raw.decode("utf-8"))["kind"] == "result"


@pytest.mark.parametrize(
    "bad",
    [
        b"{}",
        b"",
        b"[]\n",
        b'{"protocol_version":"1.0","kind":"result","ok":true,"command":"deploy","data":{}}',
        b'{"protocol_version":"1.0","kind":"result","ok":true,"command":"deploy","data":{}}\n\n',
        b'{"protocol_version":"1.0","kind":"result","ok":true,"command":"deploy","data":{}}\r\n',
        b'{"data": {}, "command": "deploy", "ok": true, "protocol_version": "1.0", "kind": "result"}\n',
        b'{"command":"deploy","command":"status","data":{},"kind":"result","ok":true,"protocol_version":"1.0"}\n',
        b'{"data":NaN,"command":"deploy","kind":"result","ok":true,"protocol_version":"1.0"}\n',
        b'{"data":{},"command":"deploy","kind":"result","ok":false,"protocol_version":"1.0"}\n',
        b'{"data":{},"command":"deploy","kind":"error","ok":true,"protocol_version":"1.0"}\n',
        b'{"data":{},"command":7,"kind":"result","ok":true,"protocol_version":"1.0"}\n',
        b'{"data":[],"command":"deploy","kind":"result","ok":true,"protocol_version":"1.0"}\n',
        b'{"data":{},"command":"deploy","kind":"result","ok":true,"protocol_version":"1.1"}\n',
        b'{"data":{},"command":"deploy","extra":1,"kind":"result","ok":true,"protocol_version":"1.0"}\n',
        b'{"data":{},"command":"deploy","kind":"result","ok":true,"protocol_version":"1.0","error":\x1b}\n',
        b"\xff\xfe\n",
    ],
)
def test_assert_json_result_rejects_noncanonical_or_invalid(bad: bytes) -> None:
    with pytest.raises(AssertionError):
        assert_json_result(bad)


def test_assert_json_result_command_expectation_and_type_misuse() -> None:
    with pytest.raises(AssertionError):
        assert_json_result(_result("deploy"), command="status")
    with pytest.raises(TypeError):
        assert_json_result(123)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Error envelope validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("code", sorted(CODE_CATEGORY))
def test_assert_json_error_all_ten_codes_and_categories(code: str) -> None:
    envelope = assert_json_error(_error(code), code=code)
    assert envelope["error"]["category"] == CODE_CATEGORY[code]
    assert envelope["error"]["exit_code"] == CODE_EXIT[code]
    with pytest.raises(AssertionError):
        assert_json_error(
            _error(code, category="bogus"), verify_exit_code_mapping=False
        )


def test_assert_json_error_host_exit_exception_and_mapping_control() -> None:
    host = _error("COMMAND_ERROR", exit_code=42, details={"host_exit_code": 42})
    assert assert_json_error(host, code=ErrorCode.COMMAND_ERROR, exit_code=42)

    reserved_host = _error(
        "COMMAND_ERROR",
        exit_code=4,
        details={"host_exit_code": 4, "remapped_from_reserved": True},
    )
    with pytest.raises(AssertionError):
        assert_json_error(reserved_host)

    inconsistent = _error("COMMAND_ERROR", exit_code=42, details={})
    with pytest.raises(AssertionError):
        assert_json_error(inconsistent)
    assert assert_json_error(inconsistent, verify_exit_code_mapping=False)


def test_assert_json_error_rejects_invalid_envelopes() -> None:
    base = json.loads(_error().decode("utf-8"))
    bad_payloads: list[bytes] = [
        _mutate(base, lambda d: d["error"].pop("details")),
        _mutate(base, lambda d: d["error"].update({"extra": 1})),
        _mutate(base, lambda d: d.update({"extra": 1})),
        _mutate(base, lambda d: d["error"].update({"code": "NOT_A_CODE"})),
        _mutate(base, lambda d: d["error"].update({"category": "unknown"})),
        _mutate(
            base,
            lambda d: d["error"].update(
                {"category": "usage", "code": "INTERNAL_ERROR"}
            ),
        ),
        _mutate(base, lambda d: d["error"].update({"exit_code": "2"})),
        _mutate(base, lambda d: d["error"].update({"exit_code": True})),
        _mutate(base, lambda d: d["error"].update({"message": 3})),
        _mutate(base, lambda d: d["error"].update({"command": 5})),
        _mutate(base, lambda d: d["error"].update({"details": []})),
        _mutate(base, lambda d: d.update({"ok": True})),
        _mutate(base, lambda d: d.update({"kind": "result"})),
        _mutate(base, lambda d: d.update({"protocol_version": "2.0"})),
    ]
    for bad in bad_payloads:
        with pytest.raises(AssertionError):
            assert_json_error(bad, verify_exit_code_mapping=False)
    with pytest.raises(AssertionError):
        assert_json_error(_error("USAGE_ERROR"), code="INTERNAL_ERROR")
    with pytest.raises(AssertionError):
        assert_json_error(_error("USAGE_ERROR"), exit_code=3)
    with pytest.raises(AssertionError):
        assert_json_error(_error("USAGE_ERROR"), command="status")
    with pytest.raises(TypeError):
        assert_json_error(_error(), code="UNKNOWN_CODE")


# ---------------------------------------------------------------------------
# Discovery document validation
# ---------------------------------------------------------------------------


def test_assert_discovery_document_accepts_golden_and_synthetic() -> None:
    raw = (FIXTURES / "discovery_svc_ctl.golden.json").read_bytes()
    assert (
        assert_discovery_document(raw, application_name="svc-ctl")["kind"]
        == "discovery"
    )
    doc = _discovery()
    doc["commands"][1]["parameters"] = [
        {
            "name": "token",
            "kind": "option",
            "opts": ["--token"],
            "required": False,
            "type": "string",
            "choices": None,
            "multiple": False,
            "description": None,
            "default": None,
            "has_default": True,
            "default_redacted": True,
            "additive_future_field": 1,
        }
    ]
    assert (
        assert_discovery_document(_canonical(doc))["commands"][1]["parameters"][0][
            "default_redacted"
        ]
        is True
    )


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.update({"extra": 1}),
        lambda d: d["application"].pop("description"),
        lambda d: d["application"].update({"version": 7}),
        lambda d: d["global_options"].reverse(),
        lambda d: d["global_options"][0].pop("choices"),
        lambda d: d["global_options"][0].update({"opts": "bad"}),
        lambda d: d["commands"].reverse(),
        lambda d: d["commands"].append(dict(d["commands"][0])),
        lambda d: d["commands"][0].pop("output_contract"),
        lambda d: d["commands"][0].update({"supports_json": False}),
        lambda d: d["commands"][0].update({"requires_confirmation": False}),
        lambda d: d["commands"][1].update({"kind": "leaf"}),
        lambda d: d["commands"][0]["parameters"][0].pop("default_redacted"),
        lambda d: d["commands"][0]["parameters"][0].update({"kind": "unknown"}),
        lambda d: d["commands"][0]["parameters"][0].update(
            {"default": "secret", "default_redacted": True}
        ),
        lambda d: d["commands"][0].update({"path": "bad  path"}),
        lambda d: d.update({"protocol_version": "1.1"}),
        lambda d: d.update({"kind": "result"}),
    ],
)
def test_assert_discovery_document_rejects_invalid(mutate: Any) -> None:
    with pytest.raises(AssertionError):
        assert_discovery_document(_mutate(_discovery(), mutate))


def test_assert_discovery_document_application_expectation() -> None:
    with pytest.raises(AssertionError):
        assert_discovery_document(_canonical(_discovery()), application_name="other")


# ---------------------------------------------------------------------------
# StreamHarness ownership, context manager, error streams, ANSI grammar
# ---------------------------------------------------------------------------


def test_harness_internal_ownership_and_rewind() -> None:
    with StreamHarness() as harness:
        assert isinstance(harness.streams, StreamSet)
        harness.streams.stdout.write("first\n")
        harness.streams.stderr.write("err\n")
        harness.write_stdin("y\n")
        assert harness.stdin_text == "y\n"
        harness.write_stdin("n\n")
        assert harness.stdin_text == "y\nn\n"
        assert harness.streams.stdin.readline() == "y\n"
        assert harness.stdout_text == "first\n"
        assert harness.stdout_bytes == b"first\n"
        assert harness.stderr_text == "err\n"
        assert harness.stderr_bytes == b"err\n"
        harness.reset()
        assert harness.stdout_bytes == b""
        assert harness.stderr_bytes == b""
        assert harness.stdin_text == ""


def test_harness_external_streams_are_never_mutated() -> None:
    stdin = io.StringIO("external-in")
    stdout = io.StringIO("external-out")
    stderr = io.StringIO("external-err")
    harness = StreamHarness(stdin=stdin, stdout=stdout, stderr=stderr)
    assert harness.streams == StreamSet(stdin=stdin, stdout=stdout, stderr=stderr)
    for accessor in (
        lambda: harness.stdin_text,
        lambda: harness.stdout_text,
        lambda: harness.stderr_text,
        lambda: harness.stdout_bytes,
        lambda: harness.stderr_bytes,
    ):
        with pytest.raises(TypeError):
            accessor()
    with pytest.raises(TypeError):
        harness.write_stdin("x")
    with harness:
        pass
    harness.reset()
    assert stdin.getvalue() == "external-in"
    assert stdout.getvalue() == "external-out"
    assert stderr.getvalue() == "external-err"
    assert not stdin.closed and not stdout.closed and not stderr.closed


def test_harness_context_manager_does_not_suppress_exceptions() -> None:
    with pytest.raises(RuntimeError, match="boom"), StreamHarness() as harness:
        harness.streams.stdout.write("kept")
        raise RuntimeError("boom")
    assert harness.stdout_text == "kept"


def test_clean_error_streams_default_and_legacy_modes() -> None:
    harness = StreamHarness()
    harness.streams.stderr.write(_error("CONFIRMATION_REQUIRED").decode("utf-8"))
    assert (
        assert_clean_error_streams(harness)["error"]["code"] == "CONFIRMATION_REQUIRED"
    )

    legacy = StreamHarness()
    legacy.streams.stdout.write("partial human output\n")
    legacy.streams.stderr.write(_error("INTERNAL_ERROR").decode("utf-8"))
    with pytest.raises(AssertionError):
        assert_clean_error_streams(legacy)
    assert (
        assert_clean_error_streams(legacy, allow_legacy_stdout=True)["error"]["code"]
        == "INTERNAL_ERROR"
    )

    empty = StreamHarness()
    with pytest.raises(AssertionError):
        assert_clean_error_streams(empty)
    with pytest.raises(TypeError):
        assert_clean_error_streams("not a harness")  # type: ignore[arg-type]


def test_no_raw_ansi_json_mode_and_human_subset() -> None:
    assert_no_raw_ansi(_result())
    with pytest.raises(AssertionError):
        assert_no_raw_ansi(b"\x1b[31mred\x1b[0m\n")
    with pytest.raises(AssertionError):
        assert_no_raw_ansi("\x1b", allow_ansi_sequences=True)
    assert_no_raw_ansi("plain text\n", allow_ansi_sequences=True)
    assert_no_raw_ansi("\x1b[31mred\x1b[0m\n", allow_ansi_sequences=True)
    assert_no_raw_ansi("\x1bc\x1bM", allow_ansi_sequences=True)
    assert_no_raw_ansi("\x1b[0;38;5;196mcolor", allow_ansi_sequences=True)
    for bad in (
        "\x1b]0;title\x07",  # OSC
        "\x1bP1$r",  # DCS
        "\x1bX",  # SOS
        "\x1b_",  # APC
        "\x1b^",  # PM
        "\x1b[31",  # incomplete CSI
        "\x1b[",  # incomplete CSI
        "\x1b[31;?",  # incomplete CSI
        "tail\x1b",  # stray ESC
        b"\xff",  # invalid UTF-8
    ):
        with pytest.raises(AssertionError):
            assert_no_raw_ansi(bad, allow_ansi_sequences=True)
    with pytest.raises(TypeError):
        assert_no_raw_ansi(None)  # type: ignore[arg-type]
