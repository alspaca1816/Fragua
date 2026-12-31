"""Pydantic output contracts and deterministic JSON and human rendering."""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ValidationError

from cliforge.core import ResolvedFormat, StreamSet
from cliforge.errors import CLIForgeError, ErrorCode, _validation_details
from cliforge.exit_codes import ExitCode

__all__ = [
    "HumanRenderer",
    "OutputContract",
    "OutputSerializationError",
    "OutputValidationError",
    "render_command_output",
]

ModelT = TypeVar("ModelT", bound=BaseModel)


class OutputValidationError(CLIForgeError):
    """A command return value failed its declared output model."""

    exit_code = ExitCode.OUTPUT_ERROR
    error_code = ErrorCode.OUTPUT_VALIDATION_ERROR
    category = "output"


class OutputSerializationError(CLIForgeError):
    """A validated command result could not be serialized as strict JSON."""

    exit_code = ExitCode.OUTPUT_ERROR
    error_code = ErrorCode.OUTPUT_SERIALIZATION_ERROR
    category = "output"


@dataclass(frozen=True, kw_only=True)
class OutputContract(Generic[ModelT]):
    """Declare the result model and optional model-aware human renderer."""

    output_model: type[ModelT]
    human_renderer: Callable[[ModelT], str] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.output_model, type) or not issubclass(
            self.output_model, BaseModel
        ):
            raise TypeError("output_model must be a Pydantic BaseModel subclass")
        if self.human_renderer is not None and not callable(self.human_renderer):
            raise TypeError("human_renderer must be callable or None")

    def validate(self, value: object) -> ModelT:
        """Return a valid model instance or raise an output validation error."""

        if isinstance(value, self.output_model):
            if type(value) is not self.output_model:
                raise OutputValidationError(
                    "Unexpected output model subclass."
                ) from TypeError("Expected the exact declared output model type.")
            return value
        try:
            return self.output_model.model_validate(value)
        except ValidationError as error:
            raise OutputValidationError(
                f"Return data failed {self.output_model.__name__} validation.",
                details=_validation_details(
                    error, frozenset(self.output_model.model_fields)
                ),
            ) from error


class HumanRenderer:
    """Render sorted ``key: value`` lines, using compact JSON for containers."""

    def __call__(self, model: BaseModel) -> str:
        return _human_payload(_json_data(model))


def _human_payload(values: dict[str, Any]) -> str:
    lines = [f"{key}: {_human_value(values[key])}" for key in sorted(values)]
    return "\n".join(lines) + "\n"


def _human_value(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, str):
        return value
    if isinstance(value, (dict, list)):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    return str(value)


def _check_finite(value: object, path: str = "data") -> None:
    if (isinstance(value, float) and not math.isfinite(value)) or (
        isinstance(value, Decimal) and not value.is_finite()
    ):
        raise ValueError(f"Non-finite number at {path}")
    if isinstance(value, Mapping):
        for index, (key, item) in enumerate(value.items()):
            _check_finite(key, f"{path}.key[{index}]")
            _check_finite(item, f"{path}.value[{index}]")
    elif isinstance(value, (list, tuple, set, frozenset)):
        for index, item in enumerate(value):
            _check_finite(item, f"{path}[{index}]")


def _json_data(model: BaseModel) -> dict[str, Any]:
    try:
        _check_finite(model.model_dump(mode="python"))
        data = model.model_dump(mode="json")
        if not isinstance(data, dict):
            raise TypeError("The output model must serialize to a JSON object")
        # Also validate the representation produced by JSON-mode serializers.
        json.dumps(data, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as error:
        raise OutputSerializationError(
            "The validated result could not be serialized as strict JSON."
        ) from error
    return data


def _json_payload(data: dict[str, Any], command: str) -> str:
    try:
        envelope = {
            "protocol_version": "1.0",
            "kind": "result",
            "ok": True,
            "command": command,
            "data": data,
        }
        serialized = json.dumps(
            envelope,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as error:
        raise OutputSerializationError(
            "The validated result could not be serialized as strict JSON."
        ) from error
    return serialized.replace("\x1b", "\\u001b") + "\n"


def _emit(payload: str, streams: StreamSet) -> None:
    try:
        streams.stdout.write(payload)
        streams.stdout.flush()
    except BrokenPipeError:
        return


def render_command_output(
    value: object,
    *,
    output_contract: OutputContract[Any],
    command: str,
    output_format: ResolvedFormat,
    streams: StreamSet,
) -> None:
    """Validate, fully render, and emit one result through injected stdout."""

    if not isinstance(output_format, ResolvedFormat):
        raise TypeError("output_format must be a ResolvedFormat")
    if not isinstance(command, str):
        raise TypeError("command must be a string")
    model = output_contract.validate(value)
    data = _json_data(model)
    if output_format is ResolvedFormat.JSON:
        payload = _json_payload(data, command)
    else:
        renderer = output_contract.human_renderer
        payload = _human_payload(data) if renderer is None else renderer(model)
        if not isinstance(payload, str):
            raise TypeError("human_renderer must return str")
    _emit(payload, streams)
