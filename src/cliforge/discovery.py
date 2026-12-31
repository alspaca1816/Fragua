"""Framework-independent non-executing command discovery (cliforge.discovery.v1).

Inspects an already-built command tree via structural duck-typing without
executing registered command callbacks, group callbacks, result callbacks, or
confirmation prompts. Importing this module loads neither Typer nor Click
(``AC-PKG-03b``); Typer applications are resolved through a lazy, in-function
import of the public ``typer.main.get_group`` API only (D-10 — never
``typer.main.get_command``). Tree construction may execute custom class
constructors; registered callbacks and confirmation prompts never run.

Redaction (``SEC-001``, D-15): parameter defaults backed by an ``envvar``,
carrying a sensitive name, or not JSON-serializable are reported as
``default: null, default_redacted: true``; the same sensitive-name rule is
applied recursively to Pydantic JSON Schema property defaults. Environment
values are never read.
"""

from __future__ import annotations

import copy
import enum
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol, get_args, get_origin, runtime_checkable

__all__ = [
    "CommandDescriptor",
    "DiscoveryDocument",
    "ParameterDescriptor",
    "discover_commands",
]

_PROTOCOL_VERSION = "1.0"
_DOCUMENT_KIND = "discovery"

# Sensitive parameter/property names trigger default redaction (SEC-001).
_SENSITIVE_NAME = re.compile(
    r"password|token|secret|key|auth|credential", re.IGNORECASE
)

# Canonical global option metadata in ratified D-9 fixture order
# (output, yes, cliforge_discover); recorded wording conflict with the
# "sorted by name" phrase in ADR-0008/AC-DISC-05 is deferred to doc remediation.
_GLOBAL_OPTIONS: tuple[dict[str, Any], ...] = (
    {
        "choices": ["auto", "human", "json"],
        "default": "auto",
        "description": "Select output format mode.",
        "name": "output",
        "opts": ["--output"],
    },
    {
        "choices": None,
        "default": False,
        "description": "Confirm designated operations without prompting.",
        "name": "yes",
        "opts": ["--yes"],
    },
    {
        "choices": None,
        "default": False,
        "description": "Emit machine-readable command discovery JSON and exit.",
        "name": "cliforge_discover",
        "opts": ["--cliforge-discover"],
    },
)

_SIMPLE_TYPE_NAMES: dict[object, str] = {
    str: "string",
    int: "integer",
    float: "float",
    bool: "boolean",
}


# ---------------------------------------------------------------------------
# Structural duck-typing protocols (ADR-0001 D2, ADR-0008 D2)
# ---------------------------------------------------------------------------


@runtime_checkable
class ChoiceTypeLike(Protocol):
    """Structural view of a Typer/Click parameter type descriptor."""

    is_choice: bool
    choices: Sequence[object] | None


@runtime_checkable
class ParameterLike(Protocol):
    """Structural view of a command parameter."""

    name: str
    opts: Sequence[str]
    required: bool
    default: object
    multiple: bool
    envvar: object
    help: str | None
    hidden: bool
    param_type_name: str


@runtime_checkable
class CommandLike(Protocol):
    """Structural view of a leaf command."""

    name: str | None
    help: str | None
    params: Sequence[ParameterLike]
    callback: object | None
    hidden: bool


@runtime_checkable
class GroupLike(Protocol):
    """Structural view of a command group holding named children."""

    commands: Mapping[str, Any]


# ---------------------------------------------------------------------------
# Frozen discovery models (D-14)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ParameterDescriptor:
    """One command parameter in deterministic discovery representation."""

    name: str
    kind: str
    opts: tuple[str, ...]
    required: bool
    type: str
    choices: tuple[str, ...] | None
    multiple: bool
    description: str | None
    default: object
    has_default: bool
    default_redacted: bool

    def to_dict(self) -> dict[str, Any]:
        """Return a fresh plain-dict representation with fixture field names."""
        return {
            "name": self.name,
            "kind": self.kind,
            "opts": list(self.opts),
            "required": self.required,
            "type": self.type,
            "choices": list(self.choices) if self.choices is not None else None,
            "multiple": self.multiple,
            "description": self.description,
            "default": copy.deepcopy(self.default),
            "has_default": self.has_default,
            "default_redacted": self.default_redacted,
        }


@dataclass(frozen=True)
class CommandDescriptor:
    """One visible leaf (or group, D-11) entry of the discovery document.

    Leaf entries omit ``kind`` to keep the byte-normative Golden Fixture 3
    shape; group entries carry ``kind: "group"``.
    """

    path: str
    name: str
    description: str | None
    kind: str | None
    requires_confirmation: bool
    confirmation_prompt: str | None
    supports_json: bool
    supported_output_modes: tuple[str, ...]
    parameters: tuple[ParameterDescriptor, ...]
    output_contract: dict[str, Any] | None

    def to_dict(self) -> dict[str, Any]:
        """Return a fresh plain-dict representation of this entry."""
        result: dict[str, Any] = {
            "path": self.path,
            "name": self.name,
            "description": self.description,
            "requires_confirmation": self.requires_confirmation,
            "confirmation_prompt": self.confirmation_prompt,
            "supports_json": self.supports_json,
            "supported_output_modes": list(self.supported_output_modes),
            "parameters": [parameter.to_dict() for parameter in self.parameters],
            "output_contract": (
                copy.deepcopy(self.output_contract)
                if self.output_contract is not None
                else None
            ),
        }
        if self.kind is not None:
            result["kind"] = self.kind
        return result


@dataclass(frozen=True)
class DiscoveryDocument:
    """Deterministic ``cliforge.discovery.v1`` document (D-14)."""

    application_name: str
    application_version: str | None
    application_description: str | None
    commands: tuple[CommandDescriptor, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a fresh plain-dict document representation."""
        return {
            "protocol_version": _PROTOCOL_VERSION,
            "kind": _DOCUMENT_KIND,
            "application": {
                "name": self.application_name,
                "version": self.application_version,
                "description": self.application_description,
            },
            "global_options": copy.deepcopy(list(_GLOBAL_OPTIONS)),
            "commands": [command.to_dict() for command in self.commands],
        }

    def to_json(self) -> str:
        """Serialize canonically (NFR-002): sorted keys, compact, LF-terminated."""
        return serialize_discovery_document(self)


# ---------------------------------------------------------------------------
# Deterministic canonical serialization
# ---------------------------------------------------------------------------


def serialize_discovery_document(document: DiscoveryDocument) -> str:
    """Serialize a document with canonical protocol JSON rules."""
    text = json.dumps(
        document.to_dict(),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return text.replace("\x1b", "\\u001b") + "\n"


# ---------------------------------------------------------------------------
# Secret redaction (SEC-001, AC-DISC-03, D-15)
# ---------------------------------------------------------------------------


def _is_json_safe(value: object) -> bool:
    try:
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError, RecursionError):
        return False
    return True


def _unwrap_default(value: object) -> object:
    """Unwrap a Typer ``DefaultPlaceholder`` to its concrete default."""
    if type(value).__name__ == "DefaultPlaceholder":
        return getattr(value, "value", None)
    return value


def _redact_schema_value(node: object, prop: str | None) -> object:
    """Recursively drop ``default`` members under sensitive property names (D-15).

    ``prop`` is the property name the current schema fragment describes
    (``None`` at the document root). Recursion covers ``properties`` and
    ``$defs``/``definitions`` mappings (whose keys re-establish the property
    context), ``items``/``additionalProperties``/``anyOf``/``oneOf``/
    ``allOf``/``prefixItems`` fragments (which inherit the current context),
    and literal ``default`` payloads whose serialized content embeds sensitive
    object keys (an instance default is dropped when any sensitive key appears
    inside it). Safe defaults are preserved untouched.
    """
    if isinstance(node, list):
        return [_redact_schema_value(item, prop) for item in node]
    if not isinstance(node, dict):
        return node
    result: dict[str, object] = {}
    for key, value in node.items():
        if key == "default":
            if prop is not None and _SENSITIVE_NAME.search(prop):
                continue
            if _embeds_sensitive_key(value):
                continue
            result[key] = copy.deepcopy(value)
            continue
        if key in ("properties", "$defs", "definitions") and isinstance(value, dict):
            result[key] = {
                name: _redact_schema_value(sub, str(name))
                for name, sub in value.items()
            }
        elif key in ("anyOf", "oneOf", "allOf", "prefixItems") and isinstance(
            value, list
        ):
            result[key] = [_redact_schema_value(item, prop) for item in value]
        elif key in ("items", "additionalProperties"):
            result[key] = _redact_schema_value(value, prop)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _embeds_sensitive_key(value: object) -> bool:
    """True when a default payload structurally embeds a sensitive key."""
    if isinstance(value, str):
        return _SENSITIVE_NAME.search(value) is not None
    if isinstance(value, dict):
        return any(
            isinstance(key, str)
            and (_SENSITIVE_NAME.search(key) is not None or _embeds_sensitive_key(item))
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_embeds_sensitive_key(item) for item in value)
    return False


def _redacted_schema(contract: Any) -> dict[str, Any]:
    model = getattr(contract, "output_model", None)
    if model is None:
        raise TypeError("output contract is missing its output model.")
    schema = model.model_json_schema()
    redacted = _redact_schema_value(schema, None)
    if not isinstance(redacted, dict):
        raise TypeError("output model JSON schema must be a mapping.")
    return redacted


def _describe_parameter(param: Any) -> ParameterDescriptor:
    name = str(getattr(param, "name", "") or "")
    default = _unwrap_default(getattr(param, "default", None))
    envvar = getattr(param, "envvar", None)
    required = bool(getattr(param, "required", False))
    sensitive = bool(envvar) or _SENSITIVE_NAME.search(name) is not None
    redacted = sensitive or not _is_json_safe(default)
    type_name, choices = _describe_type(param)
    return ParameterDescriptor(
        name=name,
        kind=str(getattr(param, "param_type_name", "option") or "option"),
        opts=tuple(str(option) for option in getattr(param, "opts", ())),
        required=required,
        type=type_name,
        choices=choices,
        multiple=bool(getattr(param, "multiple", False)),
        description=getattr(param, "help", None),
        default=None if redacted else copy.deepcopy(default),
        has_default=not required and default is not None,
        default_redacted=redacted,
    )


def _describe_parameters(command: Any) -> list[ParameterDescriptor]:
    """Describe host parameters in declaration order, excluding CLIForge options."""
    result: list[ParameterDescriptor] = []
    for param in getattr(command, "params", ()):
        if getattr(param, "_cliforge_injected", False) is True:
            continue
        result.append(_describe_parameter(param))
    return result


def _describe_type(param: Any) -> tuple[str, tuple[str, ...] | None]:
    """Map a parameter's annotation to a protocol type name (S-5).

    Unknown or unsupported annotations map to ``"unknown"`` (ADR-0008 risk
    clause) without failing discovery. Choice parameters report their
    normalized choice values.
    """
    descriptor = getattr(param, "type_descriptor", None)
    annotation = getattr(descriptor, "annotation", None)
    choices: tuple[str, ...] | None = None
    if descriptor is not None and bool(getattr(descriptor, "is_choice", False)):
        raw = getattr(descriptor, "choices", None) or ()
        choices = tuple(str(getattr(choice, "value", choice)) for choice in raw)
    return _annotation_type_name(annotation), choices


def _annotation_type_name(annotation: object) -> str:
    if annotation is None:
        return "unknown"
    origin = get_origin(annotation)
    if origin is not None:
        args = [arg for arg in get_args(annotation) if arg is not type(None)]
        if args:
            return _annotation_type_name(args[0])
        return "unknown"
    simple = _SIMPLE_TYPE_NAMES.get(annotation)
    if simple is not None:
        return simple
    if isinstance(annotation, type):
        if issubclass(annotation, enum.Enum):
            try:
                first = next(iter(annotation))
            except (StopIteration, TypeError):
                return "unknown"
            return _annotation_type_name(type(first.value))
        if issubclass(annotation, bool):
            return "boolean"
        if issubclass(annotation, int):
            return "integer"
        if issubclass(annotation, float):
            return "float"
        if issubclass(annotation, str):
            return "string"
    return "unknown"


# ---------------------------------------------------------------------------
# Tree walk and document assembly (D-11: visible groups and leaves)
# ---------------------------------------------------------------------------


def _is_group(node: Any) -> bool:
    return hasattr(node, "commands")


def _describe_leaf(path: str, command: Any) -> CommandDescriptor:
    plan = getattr(command, "_cliforge_plan", None)
    contract = getattr(plan, "contract", None) if plan is not None else None
    confirmation = getattr(plan, "confirmation", None) if plan is not None else None
    supports_json = contract is not None
    output_contract: dict[str, Any] | None = None
    if contract is not None:
        model = getattr(contract, "output_model", None)
        model_name = getattr(model, "__name__", None)
        if not isinstance(model_name, str):
            model_name = str(model_name)
        output_contract = {
            "model_name": model_name,
            "json_schema": _redacted_schema(contract),
        }
    prompt = getattr(confirmation, "prompt", None) if confirmation is not None else None
    return CommandDescriptor(
        path=path,
        name=str(getattr(command, "name", "") or ""),
        description=getattr(command, "help", None),
        kind=None,
        requires_confirmation=confirmation is not None,
        confirmation_prompt=prompt,
        supports_json=supports_json,
        supported_output_modes=(
            ("auto", "human", "json") if supports_json else ("auto", "human")
        ),
        parameters=tuple(_describe_parameters(command)),
        output_contract=output_contract,
    )


def _describe_group(path: str, group: Any) -> CommandDescriptor:
    return CommandDescriptor(
        path=path,
        name=str(getattr(group, "name", "") or ""),
        description=getattr(group, "help", None),
        kind="group",
        requires_confirmation=False,
        confirmation_prompt=None,
        supports_json=False,
        supported_output_modes=("auto", "human"),
        parameters=tuple(_describe_parameters(group)),
        output_contract=None,
    )


def _walk(
    node: Any, prefix: str, include_hidden: bool, out: list[CommandDescriptor]
) -> None:
    """Collect visible groups and leaves; hidden groups prune descendants."""
    children = getattr(node, "commands", None)
    if not isinstance(children, Mapping):
        return
    for name, child in children.items():
        path = f"{prefix} {name}" if prefix else str(name)
        hidden = bool(getattr(child, "hidden", False))
        if hidden and not include_hidden:
            continue
        if _is_group(child):
            out.append(_describe_group(path, child))
            _walk(child, path, include_hidden, out)
        else:
            out.append(_describe_leaf(path, child))


def _stored_version(root: Any) -> str | None:
    return _stored_version_from_class(type(root))


def _stored_version_from_class(cls: Any) -> str | None:
    meta = getattr(cls, "_cliforge_meta", None)
    if hasattr(meta, "version"):
        stored = getattr(meta, "version", None)
        if stored is not None:
            return str(stored)
    if isinstance(meta, dict):
        stored = meta.get("version")
        if stored is not None:
            return str(stored)
    return None


def _stored_version_from_app(app: Any) -> str | None:
    """Read stored discovery version metadata from a wrapped Typer application.

    Reads the committed root class (or lone command class) without mutating
    anything and without building the invocation tree.
    """
    info = getattr(app, "info", None)
    cls = _unwrap_default(getattr(info, "cls", None))
    if cls is None:
        for command_info in getattr(app, "registered_commands", ()):
            command_cls = _unwrap_default(getattr(command_info, "cls", None))
            if command_cls is not None:
                cls = command_cls
                break
    if cls is None:
        return None
    return _stored_version_from_class(cls)


def build_discovery_document(
    root: Any,
    *,
    version: str | None = None,
    include_hidden: bool = False,
) -> DiscoveryDocument:
    """Assemble the document from a command-tree root (the root is not an entry).

    Metadata resolution (D-8/D-18): application name, description, and version
    come from the stored ``_cliforge_meta`` on the actual root class when
    present (group and lone-command applications alike); otherwise they derive
    from the root's Typer metadata. Version precedence: explicit ``version``
    argument, then stored metadata, then ``None``.
    """
    meta = getattr(type(root), "_cliforge_meta", None)
    has_meta = meta is not None and hasattr(meta, "name")
    if version is None:
        version = _stored_version(root)
    commands: list[CommandDescriptor] = []
    _walk(root, "", include_hidden, commands)
    commands.sort(key=lambda command: command.path)
    return DiscoveryDocument(
        application_name=(
            str(getattr(meta, "name", "") or "")
            if has_meta
            else str(getattr(root, "name", "") or "")
        ),
        application_version=version,
        application_description=(
            getattr(meta, "description", None)
            if has_meta
            else getattr(root, "help", None)
        ),
        commands=tuple(commands),
    )


def _resolve_root(target: Any) -> Any:
    """Dispatch a Typer application or an already-built tree to its root (D-10)."""
    if hasattr(target, "info") and hasattr(target, "registered_commands"):
        # Lazy, in-function import of the ratified public API only. The
        # module itself never imports typer or click at top level.
        from typer.main import get_group

        return get_group(target)
    if hasattr(target, "commands") or hasattr(target, "params"):
        return target
    raise TypeError(
        "discover_commands expects a Typer application or a command tree root."
    )


def discover_commands(
    app_or_tree: Any,
    *,
    version: str | None = None,
    include_hidden: bool = False,
) -> DiscoveryDocument:
    """Build the discovery document without executing any command callbacks.

    Accepts a Typer application (resolved via ``typer.main.get_group`` — tree
    construction may run custom class constructors) or an already-built
    command tree (inspected in place). Registered callbacks, group callbacks,
    result callbacks, and confirmation prompts never execute; the input is
    never mutated. Version precedence (D-18): explicit ``version``, then
    metadata stored at adaptation, then ``None``.
    """
    if version is None and hasattr(app_or_tree, "info"):
        version = _stored_version_from_app(app_or_tree)
    return build_discovery_document(
        _resolve_root(app_or_tree),
        version=version,
        include_hidden=include_hidden,
    )
