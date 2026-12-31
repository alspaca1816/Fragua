"""Framework-independent conformance helpers for CLIForge protocol payloads."""

from __future__ import annotations

import io
import json
import re
from typing import Any, Self, TextIO, cast

from cliforge.core import StreamSet
from cliforge.errors import ErrorCode

__all__ = [
    "StreamHarness",
    "assert_clean_error_streams",
    "assert_discovery_document",
    "assert_json_error",
    "assert_json_result",
    "assert_no_raw_ansi",
]

_SUPPORTED_PROTOCOL_VERSION = "1.0"
_RESERVED_EXIT_CODES = frozenset({2, 3, 4, 5, 6, 10, 130})
_CATEGORIES = frozenset(
    {
        "usage",
        "validation",
        "cancellation",
        "confirmation",
        "output",
        "unsupported",
        "execution",
        "internal",
    }
)
_CODE_CATEGORY: dict[str, str] = {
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
_CODE_EXIT: dict[str, int] = {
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
_RESULT_KEYS = frozenset({"protocol_version", "kind", "ok", "command", "data"})
_ERROR_KEYS = frozenset({"protocol_version", "kind", "ok", "error"})
_ERROR_BODY_KEYS = frozenset(
    {"code", "category", "message", "exit_code", "command", "details"}
)
_DISCOVERY_KEYS = frozenset(
    {"protocol_version", "kind", "application", "global_options", "commands"}
)
_APPLICATION_KEYS = frozenset({"name", "version", "description"})
_GLOBAL_OPTION_KEYS = frozenset({"name", "opts", "description", "default", "choices"})
_GLOBAL_OPTION_NAMES = ["output", "yes", "cliforge_discover"]
_COMMAND_KEYS = frozenset(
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
_CONTRACT_KEYS = frozenset({"model_name", "json_schema"})
_PARAMETER_KEYS = frozenset(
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
_OUTPUT_MODES = ("auto", "human", "json")
_PARAMETER_KINDS = frozenset({"argument", "option"})
# Control-string introducers (OSC, DCS, SOS, APC, PM) and the CSI introducer
# are excluded from the supported non-string ESC final-byte subset.
_REJECTED_ESC_FINALS = frozenset({"[", "]", "P", "X", "^", "_"})
_ESC_RE = re.compile("\x1b")


class StreamHarness:
    """Injectable stream capture composing a frozen ``StreamSet``."""

    def __init__(
        self,
        *,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
    ) -> None:
        own_stdin = io.StringIO() if stdin is None else None
        own_stdout = io.StringIO() if stdout is None else None
        own_stderr = io.StringIO() if stderr is None else None
        self._own_stdin = own_stdin
        self._own_stdout = own_stdout
        self._own_stderr = own_stderr
        chosen_stdin: TextIO
        chosen_stdout: TextIO
        chosen_stderr: TextIO
        if stdin is not None and own_stdin is None:
            chosen_stdin = stdin
        elif own_stdin is not None:
            chosen_stdin = own_stdin
        else:
            raise TypeError("stdin must be a TextIO or None")
        if stdout is not None and own_stdout is None:
            chosen_stdout = stdout
        elif own_stdout is not None:
            chosen_stdout = own_stdout
        else:
            raise TypeError("stdout must be a TextIO or None")
        if stderr is not None and own_stderr is None:
            chosen_stderr = stderr
        elif own_stderr is not None:
            chosen_stderr = own_stderr
        else:
            raise TypeError("stderr must be a TextIO or None")
        self.streams = StreamSet(
            stdin=chosen_stdin,
            stdout=chosen_stdout,
            stderr=chosen_stderr,
        )

    def _require_owned(self, buffer: io.StringIO | None, name: str) -> io.StringIO:
        if buffer is None:
            raise TypeError(f"{name} is not owned by this harness.")
        return buffer

    @property
    def stdin_text(self) -> str:
        return self._require_owned(self._own_stdin, "stdin_text").getvalue()

    @property
    def stdout_text(self) -> str:
        return self._require_owned(self._own_stdout, "stdout_text").getvalue()

    @property
    def stderr_text(self) -> str:
        return self._require_owned(self._own_stderr, "stderr_text").getvalue()

    @property
    def stdout_bytes(self) -> bytes:
        return self.stdout_text.encode("utf-8")

    @property
    def stderr_bytes(self) -> bytes:
        return self.stderr_text.encode("utf-8")

    def write_stdin(self, text: str) -> None:
        buffer = self._require_owned(self._own_stdin, "write_stdin")
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        accumulated = buffer.getvalue() + text
        buffer.seek(0)
        buffer.truncate(0)
        buffer.write(accumulated)
        buffer.seek(0)

    def reset(self) -> None:
        for buffer in (self._own_stdin, self._own_stdout, self._own_stderr):
            if buffer is not None:
                buffer.seek(0)
                buffer.truncate(0)

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: object,
    ) -> None:
        return None


def _decode_payload(payload: str | bytes) -> bytes:
    if isinstance(payload, str):
        try:
            return payload.encode("utf-8")
        except UnicodeEncodeError as error:
            raise AssertionError(f"payload is not valid UTF-8 text: {error}") from error
    if isinstance(payload, bytes):
        try:
            payload.decode("utf-8")
        except UnicodeDecodeError as error:
            raise AssertionError(
                f"payload is not valid UTF-8 bytes: {error}"
            ) from error
        return payload
    raise TypeError("payload must be str or bytes")


def _canonical_bytes(value: Any) -> bytes:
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


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key {key!r}")
        result[key] = value
    return result


def _reject_non_finite(constant: str) -> Any:
    raise ValueError(f"non-finite JSON constant {constant!r}")


def _parse_canonical(payload: str | bytes, *, label: str) -> dict[str, Any]:
    raw = _decode_payload(payload)
    if not raw.endswith(b"\n"):
        raise AssertionError(f"{label}: missing trailing LF")
    if raw.endswith(b"\n\n"):
        raise AssertionError(f"{label}: multiple trailing LFs")
    if b"\r" in raw:
        raise AssertionError(f"{label}: carriage return in JSON payload")
    if b"\x1b" in raw:
        raise AssertionError(f"{label}: raw ESC byte in JSON payload")
    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_no_duplicate_keys,
            parse_constant=_reject_non_finite,
        )
    except (ValueError, RecursionError) as error:
        raise AssertionError(f"{label}: invalid canonical JSON: {error}") from error
    _require_type(parsed, dict, f"{label}: top-level JSON value must be an object")
    result = cast(dict[str, Any], parsed)
    try:
        canonical = _canonical_bytes(result)
    except (TypeError, ValueError, RecursionError) as error:
        raise AssertionError(f"{label}: noncanonical serialization: {error}") from error
    if canonical != raw:
        raise AssertionError(f"{label}: payload is not byte-for-byte canonical JSON")
    return result


def _expect_keys(
    mapping: dict[str, Any], expected: frozenset[str], *, label: str
) -> None:
    actual = frozenset(mapping)
    if actual != expected:
        raise AssertionError(
            f"{label}: key set mismatch; missing={sorted(expected - actual)}, "
            f"unexpected={sorted(actual - expected)}"
        )


def _require_type(
    value: object, expected: type[object] | tuple[type[object], ...], message: str
) -> None:
    """Assert a wire-payload field type (protocol failure, not API misuse)."""

    if not isinstance(value, expected):
        raise AssertionError(message)  # noqa: TRY004 - wire protocol assertion, not API misuse


def _require_plain_int(value: object, message: str) -> int:
    _require_type(value, int, message)
    if isinstance(value, bool):
        raise AssertionError(message)  # noqa: TRY004 - wire protocol assertion, not API misuse
    return cast(int, value)


def assert_json_result(
    payload: str | bytes,
    *,
    command: str | None = None,
) -> dict[str, Any]:
    """Validate one canonical ``cliforge.result.v1`` envelope."""

    document = _parse_canonical(payload, label="result")
    _expect_keys(document, _RESULT_KEYS, label="result")
    if document["protocol_version"] != _SUPPORTED_PROTOCOL_VERSION:
        raise AssertionError("result: unsupported protocol_version")
    if document["kind"] != "result":
        raise AssertionError("result: kind must be 'result'")
    if document["ok"] is not True:
        raise AssertionError("result: ok must be true")
    _require_type(document["command"], str, "result: command must be a string")
    _require_type(document["data"], dict, "result: data must be a JSON object")
    if command is not None and document["command"] != command:
        raise AssertionError(
            f"result: expected command {command!r}, got {document['command']!r}"
        )
    return document


def assert_json_error(
    payload: str | bytes,
    *,
    code: ErrorCode | str | None = None,
    exit_code: int | None = None,
    command: str | None = None,
    verify_exit_code_mapping: bool = True,
) -> dict[str, Any]:
    """Validate one canonical ``cliforge.error.v1`` envelope."""

    document = _parse_canonical(payload, label="error")
    _expect_keys(document, _ERROR_KEYS, label="error")
    if document["protocol_version"] != _SUPPORTED_PROTOCOL_VERSION:
        raise AssertionError("error: unsupported protocol_version")
    if document["kind"] != "error":
        raise AssertionError("error: kind must be 'error'")
    if document["ok"] is not False:
        raise AssertionError("error: ok must be false")
    body = document["error"]
    _require_type(body, dict, "error: error member must be an object")
    _expect_keys(body, _ERROR_BODY_KEYS, label="error.body")
    actual_code = body["code"]
    if not isinstance(actual_code, str) or actual_code not in _CODE_CATEGORY:
        raise AssertionError(f"error: unregistered error code {actual_code!r}")
    category = body["category"]
    if category not in _CATEGORIES:
        raise AssertionError(f"error: invalid category {category!r}")
    if category != _CODE_CATEGORY[actual_code]:
        raise AssertionError(
            f"error: category {category!r} does not match code {actual_code!r}"
        )
    _require_type(body["message"], str, "error: message must be a string")
    if body["command"] is not None:
        _require_type(body["command"], str, "error: command must be a string or null")
    actual_exit = _require_plain_int(
        body["exit_code"], "error: exit_code must be an integer"
    )
    details = body["details"]
    _require_type(details, dict, "error: details must be an object")

    if code is not None:
        expected_code = code.value if isinstance(code, ErrorCode) else code
        if not isinstance(expected_code, str) or expected_code not in _CODE_CATEGORY:
            raise TypeError("code must be a registered ErrorCode or string")
        if actual_code != expected_code:
            raise AssertionError(
                f"error: expected code {expected_code!r}, got {actual_code!r}"
            )
    if exit_code is not None:
        if isinstance(exit_code, bool) or not isinstance(exit_code, int):
            raise TypeError("exit_code must be an integer")
        if actual_exit != exit_code:
            raise AssertionError(
                f"error: expected exit_code {exit_code!r}, got {actual_exit!r}"
            )
    if command is not None and body["command"] != command:
        raise AssertionError(
            f"error: expected command {command!r}, got {body['command']!r}"
        )

    if verify_exit_code_mapping:
        canonical_exit = _CODE_EXIT[actual_code]
        host_exit = details.get("host_exit_code")
        host_path = (
            actual_code == "COMMAND_ERROR"
            and host_exit == actual_exit
            and actual_exit not in _RESERVED_EXIT_CODES
        )
        if actual_exit != canonical_exit and not host_path:
            raise AssertionError(
                f"error: exit_code {actual_exit!r} does not match canonical "
                f"mapping {canonical_exit!r} for {actual_code!r}"
            )
    return document


def _string_array(value: list[object], message: str) -> None:
    _require_type(value, list, message)
    if not all(isinstance(item, str) for item in value):
        raise AssertionError(message)


def _validate_global_options(options: Any) -> None:
    _require_type(options, list, "discovery: global_options must be an array")
    names = [
        option.get("name") if isinstance(option, dict) else None for option in options
    ]
    if names != _GLOBAL_OPTION_NAMES:
        raise AssertionError(
            f"discovery: global_options must be {_GLOBAL_OPTION_NAMES!r} in D-9 order"
        )
    for option in options:
        _expect_keys(option, _GLOBAL_OPTION_KEYS, label="discovery.global_option")
        _string_array(
            option["opts"], "discovery: global option opts must be string array"
        )
        _require_type(
            option["description"],
            str,
            "discovery: global option description must be string",
        )
        choices = option["choices"]
        if choices is not None:
            _string_array(
                choices, "discovery: global option choices must be string array or null"
            )


def _validate_parameters(parameters: Any, *, path: str) -> None:
    _require_type(
        parameters, list, f"discovery: parameters for {path!r} must be an array"
    )
    for parameter in parameters:
        _require_type(
            parameter, dict, f"discovery: parameter for {path!r} must be an object"
        )
        _require_fields(
            parameter, _PARAMETER_KEYS, label=f"discovery.parameter[{path}]"
        )
        _require_type(
            parameter["name"],
            str,
            "discovery: parameter name must be a non-empty string",
        )
        if not parameter["name"]:
            raise AssertionError("discovery: parameter name must be a non-empty string")
        if parameter["kind"] not in _PARAMETER_KINDS:
            raise AssertionError(
                f"discovery: invalid parameter kind {parameter['kind']!r}"
            )
        _string_array(
            parameter["opts"], "discovery: parameter opts must be string array"
        )
        for flag in ("required", "multiple", "has_default", "default_redacted"):
            _require_type(
                parameter[flag], bool, f"discovery: parameter {flag} must be boolean"
            )
        _require_type(
            parameter["type"], str, "discovery: parameter type must be a string"
        )
        choices = parameter["choices"]
        if choices is not None:
            _string_array(
                choices, "discovery: parameter choices must be string array or null"
            )
        if parameter["description"] is not None:
            _require_type(
                parameter["description"],
                str,
                "discovery: parameter description must be string or null",
            )
        default = parameter["default"]
        if default is not None:
            if not parameter["has_default"] or parameter["default_redacted"]:
                raise AssertionError("discovery: inconsistent visible default metadata")
        elif parameter["has_default"] and not parameter["default_redacted"]:
            raise AssertionError("discovery: redacted default metadata is inconsistent")


def _require_fields(
    mapping: dict[str, Any], required: frozenset[str], *, label: str
) -> None:
    missing = sorted(required - mapping.keys())
    if missing:
        raise AssertionError(f"{label}: missing required fields {missing}")


def _validate_commands(commands: Any) -> None:
    _require_type(commands, list, "discovery: commands must be an array")
    paths: list[str] = []
    for command in commands:
        _require_type(command, dict, "discovery: command entry must be an object")
        _require_fields(command, _COMMAND_KEYS, label="discovery.command")
        if "kind" in command and command["kind"] != "group":
            raise AssertionError("discovery: only group descriptors carry kind='group'")
        path = command["path"]
        _require_type(path, str, f"discovery: invalid command path {path!r}")
        if not path or not all(path.split(" ")):
            raise AssertionError(f"discovery: invalid command path {path!r}")
        paths.append(path)
        _require_type(
            command["name"], str, "discovery: command name must be a non-empty string"
        )
        if not command["name"]:
            raise AssertionError("discovery: command name must be a non-empty string")
        if command["description"] is not None:
            _require_type(
                command["description"],
                str,
                "discovery: command description must be string or null",
            )
        for flag in ("requires_confirmation", "supports_json"):
            _require_type(
                command[flag], bool, f"discovery: command {flag} must be boolean"
            )
        prompt = command["confirmation_prompt"]
        if command["requires_confirmation"]:
            _require_type(
                prompt, str, "discovery: required confirmation prompt must be string"
            )
        elif prompt is not None:
            raise AssertionError(
                "discovery: non-confirmation command must have null prompt"
            )
        modes = command["supported_output_modes"]
        expected_modes = (
            list(_OUTPUT_MODES) if command["supports_json"] else ["auto", "human"]
        )
        if modes != expected_modes:
            raise AssertionError(
                f"discovery: supported_output_modes {modes!r} inconsistent with "
                f"supports_json={command['supports_json']!r}"
            )
        contract = command["output_contract"]
        if command["supports_json"]:
            _require_type(
                contract,
                dict,
                "discovery: JSON-capable command requires output_contract",
            )
            _require_fields(contract, _CONTRACT_KEYS, label="discovery.output_contract")
            _require_type(
                contract["model_name"], str, "discovery: invalid output_contract fields"
            )
            _require_type(
                contract["json_schema"],
                dict,
                "discovery: invalid output_contract fields",
            )
        elif contract is not None:
            raise AssertionError(
                "discovery: legacy command must have null output_contract"
            )
        _validate_parameters(command["parameters"], path=path)
    if len(set(paths)) != len(paths):
        raise AssertionError("discovery: duplicate command paths")
    if paths != sorted(paths):
        raise AssertionError("discovery: commands must be sorted by path")


def assert_discovery_document(
    payload: str | bytes,
    *,
    application_name: str | None = None,
) -> dict[str, Any]:
    """Validate one canonical ``cliforge.discovery.v1`` document."""

    document = _parse_canonical(payload, label="discovery")
    _expect_keys(document, _DISCOVERY_KEYS, label="discovery")
    if document["protocol_version"] != _SUPPORTED_PROTOCOL_VERSION:
        raise AssertionError("discovery: unsupported protocol_version")
    if document["kind"] != "discovery":
        raise AssertionError("discovery: kind must be 'discovery'")
    application = document["application"]
    _require_type(application, dict, "discovery: application must be an object")
    _expect_keys(application, _APPLICATION_KEYS, label="discovery.application")
    _require_type(
        application["name"], str, "discovery: application.name must be a string"
    )
    if application["version"] is not None:
        _require_type(
            application["version"],
            str,
            "discovery: application.version must be string or null",
        )
    if application["description"] is not None:
        _require_type(
            application["description"],
            str,
            "discovery: application.description must be string or null",
        )
    if application_name is not None and application["name"] != application_name:
        raise AssertionError(
            f"discovery: expected application_name {application_name!r}, "
            f"got {application['name']!r}"
        )
    _validate_global_options(document["global_options"])
    _validate_commands(document["commands"])
    return document


def assert_clean_error_streams(
    harness: StreamHarness,
    *,
    allow_legacy_stdout: bool = False,
) -> dict[str, Any]:
    """Validate one JSON-mode error envelope on stderr and stdout separation."""

    if not isinstance(harness, StreamHarness):
        raise TypeError("harness must be a StreamHarness")
    if not allow_legacy_stdout and harness.stdout_bytes:
        raise AssertionError("error streams: stdout must be empty (0 bytes)")
    return assert_json_error(harness.stderr_text)


def _ansi_sequence_length(text: str, start: int) -> int:
    index = start + 1
    length = len(text)
    if index < length and text[index] == "[":
        index += 1
        while index < length and "0" <= text[index] <= "?":
            index += 1
        while index < length and " " <= text[index] <= "/":
            index += 1
        if index >= length or not "@" <= text[index] <= "~":
            raise AssertionError("human ANSI: incomplete or malformed CSI sequence")
        return index + 1 - start
    while index < length and " " <= text[index] <= "/":
        index += 1
    if index >= length or not "0" <= text[index] <= "~":
        raise AssertionError("human ANSI: incomplete or malformed ESC sequence")
    if text[index] in _REJECTED_ESC_FINALS:
        raise AssertionError(
            f"human ANSI: unsupported control-string introducer {text[index]!r}"
        )
    return index + 1 - start


def assert_no_raw_ansi(
    payload: str | bytes,
    *,
    allow_ansi_sequences: bool = False,
) -> None:
    """Validate raw ESC absence (JSON) or the bounded human ANSI subset."""

    text = _decode_payload(payload).decode("utf-8")
    if not allow_ansi_sequences:
        if _ESC_RE.search(text) is not None:
            raise AssertionError("raw ESC byte is forbidden in JSON streams")
        return
    position = 0
    while True:
        match = _ESC_RE.search(text, position)
        if match is None:
            return
        start = match.start()
        try:
            length = _ansi_sequence_length(text, start)
        except AssertionError as error:
            raise AssertionError(f"human ANSI at offset {start}: {error}") from error
        position = start + length
