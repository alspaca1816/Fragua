"""Typer adapter and command execution wrapper.

Compatibility baseline (Owner-ratified v3): T1-T6, C1a-C1b, C2-C11, G1-G8,
L1-L3. Verified against Typer 0.29.3 only; no standalone or private Click
imports. See tests/test_typer_pinned_compat.py for the pinned surface suite.
"""

from __future__ import annotations

import errno
import io
import sys
import warnings
from collections.abc import Callable, Sequence
from copy import copy
from dataclasses import dataclass
from functools import lru_cache
from importlib import metadata
from typing import Any, ParamSpec, TypeVar

import typer
from typer.core import TyperCommand, TyperGroup
from typer.main import get_group

from cliforge.confirmation import ConfirmationSpec, enforce_confirmation
from cliforge.core import (
    ExecutionConfig,
    OutputMode,
    ResolvedFormat,
    StreamSet,
    resolve_output_format,
)
from cliforge.discovery import build_discovery_document, serialize_discovery_document
from cliforge.errors import (
    ErrorEnvelope,
    UnsupportedOutputError,
    emit_error,
    map_exception_to_envelope,
)
from cliforge.exit_codes import ExitCode
from cliforge.output import OutputContract, render_command_output

__all__ = ["CLIForge", "CLIForgeConfigurationError", "adapt_typer"]

_TYPER_VERIFIED = "0.29.3"
_TYPER_MIN = (0, 29, 2)
_TYPER_MAX = (1, 0, 0)
_PYDANTIC_MIN = (2, 5, 3)
_PYDANTIC_MAX = (3, 0, 0)
_OUTPUT_OPTION = "--output"
_YES_OPTION = "--yes"
_DISCOVER_OPTION = "--cliforge-discover"
_OPTIONS_META_KEY = "cliforge.adapters.typer.options"
_STATE_ATTR = "_cliforge_invocation"
_CLINFORGE_OPTION_NAMES = frozenset({"output", "yes", "cliforge_discover"})
_EAGER_PROBE = object()
_P = ParamSpec("_P")
_R = TypeVar("_R")


class CLIForgeConfigurationError(Exception):
    """Refuse adaptation when the host Typer build or shape is incompatible."""


@dataclass(slots=True)
class _InvocationState:
    config: ExecutionConfig
    streams: StreamSet
    emit_errors: bool
    # Mutable provenance recorded as the invocation resolves output options.
    # Provenance preserves the resolved error format and canonical command path
    # for any later failure (leaf callback, root/group, or teardown).
    error_format: ResolvedFormat | None = None
    error_command: str | None = None
    emitted: bool = False
    first_exit_code: int | None = None


@dataclass(frozen=True, slots=True)
class _RootResult:
    """Distinguish normal root invoke completion from an Exit code return."""

    value: object


@dataclass(frozen=True, slots=True)
class _CommandPlan:
    contract: OutputContract[Any] | None
    confirmation: ConfirmationSpec | None


@dataclass(frozen=True, slots=True)
class _OptionValues:
    output: OutputMode | None
    yes: bool | None
    discover: bool | None


class _DiscoveryRequested(Exception):
    """Internal sentinel: recognized discovery flag short-circuits execution."""


@dataclass(frozen=True, slots=True)
class _CliforgeMeta:
    """Discovery metadata (D-8/D-18) stored on CLIForge-owned classes only."""

    name: str
    description: str | None
    version: str | None


_NO_PLAN = _CommandPlan(None, None)
_DEFAULT_CONFIG = ExecutionConfig()


def _unwrap_default(value: Any) -> Any:
    if type(value).__name__ == "DefaultPlaceholder":
        return getattr(value, "value", None)
    return value


def _parse_version(value: str) -> tuple[int, ...]:
    parts: list[int] = []
    for chunk in value.split("."):
        digits = ""
        for char in chunk:
            if not char.isdigit():
                break
            digits += char
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts)


def _pad(version: tuple[int, ...]) -> tuple[int, int, int]:
    padded = version + (0, 0, 0)
    return (padded[0], padded[1], padded[2])


def _check_dependencies() -> None:
    try:
        found_typer = metadata.version("typer")
    except metadata.PackageNotFoundError as error:
        raise CLIForgeConfigurationError(
            "CLIForge: Typer distribution metadata is unavailable."
        ) from error
    parsed_typer = _pad(_parse_version(found_typer))
    if parsed_typer < _TYPER_MIN or parsed_typer >= _TYPER_MAX:
        raise CLIForgeConfigurationError(
            f"CLIForge: Typer {found_typer} is outside the supported range "
            "typer>=0.29.2,<1.0.0."
        )
    if found_typer != _TYPER_VERIFIED:
        warnings.warn(
            f"CLIForge: Typer {found_typer} is unverified; compatibility is "
            "verified only with Typer 0.29.3. A runtime surface probe will be "
            "performed, but compatibility is not guaranteed.",
            UserWarning,
            stacklevel=3,
        )
        _probe_surface()

    try:
        found_pydantic = metadata.version("pydantic")
    except metadata.PackageNotFoundError:
        found_pydantic = "unknown"
    if found_pydantic != "unknown":
        parsed_pydantic = _pad(_parse_version(found_pydantic))
        if parsed_pydantic < _PYDANTIC_MIN or parsed_pydantic >= _PYDANTIC_MAX:
            warnings.warn(
                f"CLIForge: Pydantic {found_pydantic} is outside the supported "
                "range pydantic>=2.5.3,<3.0.0.",
                UserWarning,
                stacklevel=3,
            )


def _probe_surface() -> None:
    """Check ratified production compatibility surfaces; P1 is test-only."""
    probe_app = typer.Typer(add_completion=False)
    probe_group = TyperGroup(name="probe")
    probe_command = TyperCommand("probe")
    checks: tuple[tuple[str, object, tuple[str, ...]], ...] = (
        ("typer.main.get_group", get_group, ()),
        ("typer.Typer.info", probe_app, ("info",)),
        ("typer.Typer.registered_callback", probe_app, ("registered_callback",)),
        ("typer.Typer.registered_commands", probe_app, ("registered_commands",)),
        ("typer.core.TyperGroup.__init__", TyperGroup, ("__init__",)),
        ("typer.core.TyperCommand.__init__", TyperCommand, ("__init__",)),
        ("typer.core.TyperGroup.commands", probe_group, ("commands",)),
        ("typer.core.TyperGroup.invoke", probe_group, ("invoke",)),
        ("typer.core.TyperCommand.invoke", probe_command, ("invoke",)),
        ("typer.core.TyperGroup.main", probe_group, ("main",)),
        ("typer.core.TyperCommand.main", probe_command, ("main",)),
        ("typer.core.TyperGroup.make_context", probe_group, ("make_context",)),
        ("typer.core.TyperCommand.make_context", probe_command, ("make_context",)),
        ("Command.params", probe_command, ("params",)),
        ("Command.callback", probe_command, ("callback",)),
        ("Command.name", probe_command, ("name",)),
    )
    for symbol, owner, attributes in checks:
        if owner is None:
            raise CLIForgeConfigurationError(
                f"CLIForge compatibility probe failed: missing symbol {symbol}."
            )
        for attribute in attributes:
            if not hasattr(owner, attribute):
                raise CLIForgeConfigurationError(
                    f"CLIForge compatibility probe failed: {symbol} missing "
                    f"attribute {attribute}."
                )


@lru_cache(maxsize=1)
def _build_option_templates() -> tuple[Any, ...]:
    def placeholder(
        output: OutputMode | None = typer.Option(None, "--output"),  # noqa: B008
        yes: bool | None = typer.Option(None, "--yes"),
        cliforge_discover: bool | None = typer.Option(None, "--cliforge-discover"),
    ) -> None:
        return None

    app = typer.Typer(add_completion=False)
    app.command()(placeholder)
    group = get_group(app)
    command = next(iter(group.commands.values()))
    params = {param.name: param for param in command.params}
    output_param = params.get("output")
    yes_param = params.get("yes")
    discover_param = params.get("cliforge_discover")
    if output_param is None or yes_param is None or discover_param is None:
        raise CLIForgeConfigurationError(
            "CLIForge: placeholder option construction did not produce "
            "--output/--yes/--cliforge-discover."
        )
    return output_param, yes_param, discover_param


def _option_templates() -> tuple[Any, ...]:
    return _build_option_templates()


def _inject_cliforge_options(params: list[Any]) -> None:
    """Append CLIForge-owned --output/--yes option templates to a param list.

    Each injected param is tagged with ``_cliforge_injected`` so recursive
    collision validation can distinguish CLIForge-managed options from host
    options that would actually collide. Only CLIForge-owned params are tagged;
    host command objects and their existing params are never modified.
    """
    for template in _option_templates():
        option = copy(template)
        object.__setattr__(option, "_cliforge_injected", True)
        params.append(option)


def _is_cliforge_injected(param: Any) -> bool:
    return getattr(param, "_cliforge_injected", False) is True


def _combine_classes(
    base: type[Any], host: type[Any] | None, *, fresh: bool = False
) -> type[Any]:
    if host is None or host is base:
        if fresh:
            return type(f"_Cliforge{base.__name__}", (base,), {})
        return base
    anchor = TyperGroup if issubclass(base, TyperGroup) else TyperCommand
    if not issubclass(host, anchor):
        raise CLIForgeConfigurationError(
            f"CLIForge: host class {host.__name__} is not a {anchor.__name__} subclass."
        )
    try:
        return type(f"_CliforgeComposed{base.__name__}", (base, host), {})
    except TypeError as error:
        raise CLIForgeConfigurationError(
            f"CLIForge: cannot compose {base.__name__} with host class {host.__name__}."
        ) from error


def _probe_layout(host_cls: type[Any], composed: type[Any]) -> None:
    """Probe in-place __class__ compatibility on a disposable object only."""
    try:
        instance = object.__new__(host_cls)
    except TypeError as error:
        raise CLIForgeConfigurationError(
            f"CLIForge: cannot create a layout probe for {host_cls.__name__}."
        ) from error
    try:
        instance.__class__ = composed
    except TypeError as error:
        raise CLIForgeConfigurationError(
            f"CLIForge: incompatible in-place class layout for {host_cls.__name__}."
        ) from error


def _invoke_state(ctx: Any) -> _InvocationState | None:
    return getattr(ctx.find_root().command, _STATE_ATTR, None)


def _pop_option_values(ctx: Any) -> _OptionValues:
    # CLIForge-owned options use reserved destinations (--output, --yes,
    # --cliforge-discover); host parameters with those destinations are
    # refused as collisions, so ordinary host params such as ``discover``
    # remain untouched.
    return _OptionValues(
        output=ctx.params.pop("output", None),
        yes=ctx.params.pop("yes", None),
        discover=ctx.params.pop("cliforge_discover", None),
    )


def _recognize_discovery(ctx: Any, args: Sequence[str]) -> bool:
    """Recognize ``--cliforge-discover`` per ratified D-13/D-17 semantics.

    Runs after successful root parsing, before any callback. Skipped during
    shell completion (resilient parsing). Root-position flags are recognized
    from Click-parsed ``ctx.params`` (zero false positives); leaf-position
    flags are recognized by an exact-token scan of the raw root arguments that
    stops at the first ``--`` separator, and is suppressed when the flag token
    was consumed as a root option value (D-17 rule 4). The leaf option-value
    residual is ratified: a flag token consumed as a leaf option value
    triggers discovery (addendum §2.5).
    """
    if ctx.resilient_parsing:
        return False
    if ctx.params.get("cliforge_discover") is True:
        return True
    for token in args:
        if token == "--":
            return False
        if token == _DISCOVER_OPTION:
            for value in ctx.params.values():
                if value == _DISCOVER_OPTION:
                    return False
            return True
    return False


def _publish_options(ctx: Any, values: _OptionValues) -> None:
    ctx.meta.setdefault(_OPTIONS_META_KEY, {}).update(
        {"output": values.output, "yes": values.yes}
    )


def _options_meta(ctx: Any) -> dict[str, Any]:
    meta = ctx.find_root().meta
    stored = meta.get(_OPTIONS_META_KEY)
    if not isinstance(stored, dict):
        stored = {}
        meta[_OPTIONS_META_KEY] = stored
    return stored


def _record_error_provenance(
    state: _InvocationState,
    output_format: ResolvedFormat,
    command: str | None,
) -> None:
    """Record the resolved error format and canonical command path.

    Provenance implements the single precedence chain
    (leaf explicit > root explicit > config default > auto/TTY) and is the
    authoritative source for error-envelope formatting on every later failure.
    """
    state.error_format = output_format
    state.error_command = command


def _error_format(state: _InvocationState, ctx: Any | None = None) -> ResolvedFormat:
    # Provenance (leaf > root > config, already resolved) takes precedence.
    if state.error_format is not None:
        return state.error_format
    mode = state.config.output_mode
    if ctx is not None:
        explicit = _options_meta(ctx).get("output")
        if explicit is not None:
            mode = explicit
    if mode not in (OutputMode.AUTO, OutputMode.HUMAN, OutputMode.JSON):
        mode = OutputMode(mode)
    return resolve_output_format(mode, state.streams)


def _report_failure(
    error: BaseException,
    command: str | None,
    state: _InvocationState,
    ctx: Any | None = None,
) -> None:
    # Exactly-once emission with first-failure exit-code preservation: once an
    # error frame has been emitted, later failures (for example a teardown
    # callback that also raises) neither re-emit nor replace the exit code.
    if state.emitted:
        raise SystemExit(state.first_exit_code or int(ExitCode.COMMAND_ERROR))
    try:
        envelope: ErrorEnvelope | None = map_exception_to_envelope(
            error, command=command, debug=state.config.debug
        )
        if envelope is not None:
            emit_error(
                envelope,
                output_format=_error_format(state, ctx),
                streams=state.streams,
            )
        status = (
            envelope.error.exit_code if envelope is not None else int(ExitCode.SUCCESS)
        )
    except BaseException:  # noqa: BLE001
        raise SystemExit(int(ExitCode.INTERNAL_ERROR)) from None
    state.emitted = True
    state.first_exit_code = status
    raise SystemExit(status)


def _epipe(error: BaseException) -> bool:
    return isinstance(error, BrokenPipeError) or (
        isinstance(error, OSError) and error.errno == errno.EPIPE
    )


def _errno_epipe(error: BaseException) -> bool:
    """G4-B qualification: exact errno.EPIPE match, matching Typer's native test."""

    return isinstance(error, OSError) and error.errno == errno.EPIPE


def _leaf_command_name(ctx: Any) -> str:
    chain: list[str] = []
    current: Any = ctx
    while current is not None:
        if current.parent is not None and current.info_name is not None:
            chain.append(str(current.info_name))
        current = current.parent
    chain.reverse()
    return " ".join(chain) if chain else str(getattr(ctx.command, "name", "") or "")


def _command_path_from_parent(info_name: str | None, parent: Any) -> str:
    """Build the canonical command path from the parent context chain.

    Used when a leaf's own context cannot be constructed (parse/validation
    failure), so the command path is assembled from the resolved parent chain
    plus the leaf's info_name.
    """
    chain: list[str] = []
    current: Any = parent
    while current is not None:
        if current.parent is not None and current.info_name is not None:
            chain.append(str(current.info_name))
        current = current.parent
    chain.reverse()
    if info_name is not None:
        chain.append(str(info_name))
    return " ".join(chain)


def _resolve_options(
    leaf: _OptionValues,
    root: dict[str, Any],
    state: _InvocationState,
) -> tuple[OutputMode, bool, ResolvedFormat]:
    mode = leaf.output if leaf.output is not None else root.get("output")
    if mode is None:
        mode = state.config.output_mode
    if mode not in (OutputMode.AUTO, OutputMode.HUMAN, OutputMode.JSON):
        mode = OutputMode(mode)
    yes = bool(leaf.yes or root.get("yes") or state.config.yes)
    return mode, yes, resolve_output_format(mode, state.streams)


def _extract_plan(command: Any) -> _CommandPlan:
    stored = getattr(command, "_cliforge_plan", None)
    return stored if isinstance(stored, _CommandPlan) else _NO_PLAN


def _run_leaf(
    command: Any,
    ctx: Any,
    state: _InvocationState,
    invoke_callback: Callable[[], Any],
) -> Any:
    command_path = _leaf_command_name(ctx)
    try:
        leaf_values = _pop_option_values(ctx)
        plan = _extract_plan(command)
        mode, yes, output_format = _resolve_options(
            leaf_values, _options_meta(ctx), state
        )
        # Record provenance so later failures use the resolved format and path.
        _record_error_provenance(state, output_format, command_path)
        if plan.contract is None and mode is OutputMode.JSON:
            raise UnsupportedOutputError(
                f"Command '{command_path}' does not declare a structured "
                "output contract and cannot emit JSON.",
                details={
                    "requested_mode": "json",
                    "supported_modes": ["auto", "human"],
                },
            )
        if plan.confirmation is not None:
            enforce_confirmation(command_path, plan.confirmation, yes, state.streams)
        value = invoke_callback()
        if plan.contract is not None:
            render_command_output(
                value,
                output_contract=plan.contract,
                command=command_path,
                output_format=output_format,
                streams=state.streams,
            )
        return value
    except BrokenPipeError as error:
        # G4-B: preserve only exact errno.EPIPE for Typer's native _main
        # handler; other BrokenPipeError representations follow normal errors.
        if _errno_epipe(error):
            raise
        if state.emit_errors:
            _report_failure(error, command_path, state, ctx)
        raise
    except OSError as error:
        if _errno_epipe(error):
            raise
        if state.emit_errors:
            _report_failure(error, command_path, state, ctx)
        raise
    except SystemExit:
        raise
    except BaseException as error:
        if not state.emit_errors:
            raise
        _report_failure(error, command_path, state, ctx)


class _CliforgeLeaf(TyperCommand):
    def invoke(self, ctx: Any) -> Any:
        state = _invoke_state(ctx)
        if state is None:
            return super().invoke(ctx)
        return _run_leaf(
            self, ctx, state, lambda: super(_CliforgeLeaf, self).invoke(ctx)
        )

    def make_context(
        self,
        info_name: str | None,
        args: list[str],
        parent: Any = None,
        **extra: Any,
    ) -> Any:
        try:
            return super().make_context(info_name, args, parent=parent, **extra)
        except SystemExit:
            raise
        except BaseException as error:
            if _errno_epipe(error):
                # G4-B: delegate to Typer's native _main EPIPE handler.
                raise
            state = (
                getattr(parent.find_root().command, _STATE_ATTR, None)
                if parent is not None
                else None
            )
            if state is None or not state.emit_errors:
                raise
            # The command was resolved before its parameters failed to parse;
            # attribute the canonical path and preserve root provenance.
            _report_failure(
                error, _command_path_from_parent(info_name, parent), state, None
            )


class _CliforgeLone(TyperCommand):
    def __init__(self, name: str | None, **attrs: Any) -> None:
        super().__init__(name, **attrs)
        _inject_cliforge_options(self.params)

    def make_context(
        self,
        info_name: str | None,
        args: list[str],
        parent: Any = None,
        **extra: Any,
    ) -> Any:
        if parent is not None:
            return super().make_context(info_name, args, parent=parent, **extra)
        # Preserve the pristine argument list for D-13/D-17 recognition;
        # Click's parser consumes the caller's list in place.
        recognition_args = list(args)
        try:
            ctx = super().make_context(info_name, args, parent=parent, **extra)
        except SystemExit:
            raise
        except BaseException as error:
            if _errno_epipe(error):
                # G4-B: delegate to Typer's native _main EPIPE handler.
                raise
            state = getattr(self, _STATE_ATTR, None)
            if state is None or not state.emit_errors:
                raise
            # The lone command is itself the resolved command; attribute its name.
            _report_failure(error, self.name, state)
        if _recognize_discovery(ctx, recognition_args):
            raise _DiscoveryRequested()
        return ctx

    def invoke(self, ctx: Any) -> Any:
        state = _invoke_state(ctx)
        if ctx.parent is not None or state is None:
            return super().invoke(ctx)
        _publish_options(ctx, _pop_option_values(ctx))
        value = _run_leaf(
            self, ctx, state, lambda: super(_CliforgeLone, self).invoke(ctx)
        )
        return _RootResult(value)

    def main(
        self,
        args: Sequence[str] | None = None,
        prog_name: str | None = None,
        complete_var: str | None = None,
        standalone_mode: bool = True,
        windows_expand_args: bool = True,
        **extra: Any,
    ) -> Any:
        return _run_main(
            self,
            owner=_CliforgeLone,
            args=args,
            prog_name=prog_name,
            complete_var=complete_var,
            standalone_mode=standalone_mode,
            windows_expand_args=windows_expand_args,
            **extra,
        )


class _CliforgeGroup(TyperGroup):
    def __init__(self, **attrs: Any) -> None:
        super().__init__(**attrs)
        forge = getattr(type(self), "_cliforge_forge", None)
        if forge is None:
            return
        # Validate nested collisions on the fresh invocation tree before any
        # CLIForge option injection or descendant wrapping. This covers late
        # native registrations on an already-adapted group-shaped application.
        _reject_descendant_collisions(self)
        _inject_cliforge_options(self.params)
        _wrap_descendants(self, forge)

    def make_context(
        self,
        info_name: str | None,
        args: list[str],
        parent: Any = None,
        **extra: Any,
    ) -> Any:
        # Click's parser consumes the args list in place during parsing;
        # keep a pristine copy for D-13/D-17 raw-token recognition (the "--"
        # separator must be visible as the host supplied it).
        recognition_args = list(args)
        try:
            ctx = super().make_context(info_name, args, parent=parent, **extra)
        except SystemExit:
            raise
        except BaseException as error:
            if _errno_epipe(error):
                # G4-B: delegate to Typer's native _main EPIPE handler.
                raise
            state = getattr(self, _STATE_ATTR, None)
            if state is None or not state.emit_errors:
                raise
            _report_failure(error, None, state)
        if parent is None and _recognize_discovery(ctx, recognition_args):
            raise _DiscoveryRequested()
        return ctx

    def invoke(self, ctx: Any) -> Any:
        state = _invoke_state(ctx)
        if state is None:
            return super().invoke(ctx)
        try:
            if ctx.parent is None:
                values = _pop_option_values(ctx)
                _publish_options(ctx, values)
                _record_error_provenance(
                    state,
                    _resolve_options(values, _options_meta(ctx), state)[2],
                    state.error_command,
                )
            value = super().invoke(ctx)
        except BrokenPipeError as error:
            # G4-B: preserve only exact errno.EPIPE for Typer's native handler.
            if _errno_epipe(error):
                raise
            if state.emit_errors:
                _report_failure(error, state.error_command, state, ctx)
            raise
        except OSError as error:
            if _errno_epipe(error):
                raise
            if state.emit_errors:
                _report_failure(error, state.error_command, state, ctx)
            raise
        except SystemExit:
            raise
        except BaseException as error:
            if _errno_epipe(error):
                # G4-B: preserve the original EPIPE for Typer's handler.
                raise
            if not state.emit_errors:
                raise
            _report_failure(error, state.error_command, state, ctx)
        return _RootResult(value) if ctx.parent is None else value

    def main(
        self,
        args: Sequence[str] | None = None,
        prog_name: str | None = None,
        complete_var: str | None = None,
        standalone_mode: bool = True,
        windows_expand_args: bool = True,
        **extra: Any,
    ) -> Any:
        return _run_main(
            self,
            owner=_CliforgeGroup,
            args=args,
            prog_name=prog_name,
            complete_var=complete_var,
            standalone_mode=standalone_mode,
            windows_expand_args=windows_expand_args,
            **extra,
        )


def _run_main(
    self: Any,
    *,
    owner: type[Any],
    args: Sequence[str] | None,
    prog_name: str | None,
    complete_var: str | None,
    standalone_mode: bool,
    windows_expand_args: bool,
    **extra: Any,
) -> Any:
    config: ExecutionConfig = getattr(type(self), "_cliforge_config", ExecutionConfig())
    streams = _prepare_streams()
    prior = getattr(self, _STATE_ATTR, _EAGER_PROBE)
    state = _InvocationState(
        config=config, streams=streams, emit_errors=bool(standalone_mode)
    )
    setattr(self, _STATE_ATTR, state)
    try:
        try:
            result = super(owner, self).main(
                args=args,
                prog_name=prog_name,
                complete_var=complete_var,
                standalone_mode=False,
                windows_expand_args=windows_expand_args,
                **extra,
            )
        except _DiscoveryRequested:
            # Recognized discovery flag (root or leaf position): emit the
            # document and short-circuit before any callback (D-13, S-3, S-6).
            return _emit_discovery(self, state, standalone_mode)
        except Exception as error:
            # Teardown/setup failures that escape Typer's native _main
            # handler. SystemExit/KeyboardInterrupt propagate untouched.
            # G4-B: EPIPE raised inside _main's guarded region is handled
            # by Typer itself (wrapper installation + SystemExit(1)); an
            # EPIPE reaching this point has escaped that region, so the
            # original exception is preserved rather than converted.
            if _errno_epipe(error):
                raise
            if not state.emit_errors:
                raise
            _report_failure(error, state.error_command, state, None)
    finally:
        if prior is _EAGER_PROBE:
            try:
                delattr(self, _STATE_ATTR)
            except AttributeError:
                pass
        else:
            setattr(self, _STATE_ATTR, prior)

    if isinstance(result, _RootResult):
        if standalone_mode:
            raise SystemExit(int(ExitCode.SUCCESS))
        return result.value

    if not standalone_mode:
        return result
    # _main returned a bare host Exit code (for example teardown KeyboardInterrupt).
    try:
        code = int(result)
    except (TypeError, ValueError):
        code = int(ExitCode.INTERNAL_ERROR)
    if state.emitted:
        # A structured failure was already emitted; preserve its exit code.
        raise SystemExit(state.first_exit_code or int(ExitCode.COMMAND_ERROR))
    envelope = map_exception_to_envelope(
        typer.Exit(code), command=state.error_command, debug=config.debug
    )
    if envelope is not None:
        emit_error(
            envelope,
            output_format=_error_format(state, None),
            streams=streams,
        )
        state.emitted = True
    raise SystemExit(code if envelope is None else envelope.error.exit_code)


def _emit_discovery(
    root_command: Any, state: _InvocationState, standalone_mode: bool
) -> Any:
    """Build, serialize, and emit the discovery document (S-3/S-6).

    One serialized payload through the prepared streams; EPIPE exits 1
    without an envelope in both modes; document-build failures fail closed
    with ``INTERNAL_ERROR`` (exit 10). Standalone mode raises
    ``SystemExit(0)``; explicit non-standalone mode returns integer ``0``
    without raising.
    """
    meta = getattr(type(root_command), "_cliforge_meta", None)
    version = meta.version if isinstance(meta, _CliforgeMeta) else None
    try:
        document = build_discovery_document(root_command, version=version)
        payload = serialize_discovery_document(document)
    except BaseException as error:  # noqa: BLE001
        if _epipe(error):
            raise SystemExit(int(ExitCode.COMMAND_ERROR)) from None
        envelope = map_exception_to_envelope(
            error, command=None, debug=state.config.debug
        )
        if envelope is not None:
            emit_error(
                envelope,
                output_format=_error_format(state, None),
                streams=state.streams,
            )
        raise SystemExit(int(ExitCode.INTERNAL_ERROR)) from None
    try:
        state.streams.stdout.write(payload)
        state.streams.stdout.flush()
    except BrokenPipeError:
        raise SystemExit(int(ExitCode.COMMAND_ERROR)) from None
    if standalone_mode:
        raise SystemExit(int(ExitCode.SUCCESS))
    return 0


def _prepare_streams() -> StreamSet:
    """Build a StreamSet from the current stdio without replacing it.

    Supported stream contract (G4): CLIForge never replaces, wraps, rebinds, or
    monkey-patches caller streams and never manipulates file descriptors.
    Standard eligible ``io.TextIOWrapper`` streams are reconfigured in place to
    UTF-8 / strict / LF so non-ASCII output is deterministic. Non-``TextIOWrapper``
    custom streams are used as-is and must themselves support UTF-8 for non-ASCII
    output; encoding failures are not silently wrapped or replaced but surface
    through the deterministic fail-closed error taxonomy (INTERNAL_ERROR).
    """
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            reconfigure = getattr(stream, "reconfigure", None)
            if callable(reconfigure):
                reconfigure(encoding="utf-8", errors="strict", newline="\n")
    return StreamSet(stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)


def _attach(obj: Any, name: str, value: Any) -> None:
    setattr(obj, name, value)


def _meta_for_tree(tree: Any, version: str | None) -> _CliforgeMeta:
    """Build discovery metadata (D-8/D-18) from the validated host tree."""
    return _CliforgeMeta(
        name=str(getattr(tree, "name", "") or ""),
        description=getattr(tree, "help", None),
        version=version,
    )


def _wrap_descendants(group: TyperGroup, forge: CLIForge) -> None:
    for command in list(group.commands.values()):
        if isinstance(command, TyperGroup):
            host_cls: type[Any] = command.__class__
            composed = _combine_classes(_CliforgeGroup, host_cls)
            _probe_layout(host_cls, composed)
            _attach(command, "__class__", composed)
            _wrap_descendants(command, forge)
        elif isinstance(command, TyperCommand):
            host_cls = command.__class__
            composed = _combine_classes(_CliforgeLeaf, host_cls)
            _probe_layout(host_cls, composed)
            _attach(command, "__class__", composed)
            _attach(command, "_cliforge_plan", forge._plan_for(command.callback))
            for template in _option_templates():
                template_name = getattr(template, "name", None)
                already_injected = any(
                    _is_cliforge_injected(param)
                    and getattr(param, "name", None) == template_name
                    for param in command.params
                )
                if not already_injected:
                    option = copy(template)
                    object.__setattr__(option, "_cliforge_injected", True)
                    command.params.append(option)


def _host_collisions(tree: TyperGroup) -> list[str]:
    """Collect reserved-name/--output/--yes collisions across the whole tree.

    Walks the root group (whose params are the root callback params), every
    nested subgroup (whose params are the subgroup callback params), and every
    leaf command at arbitrary nesting depth. Read-only: uses only the tree
    already built by get_group.
    """
    collisions: list[str] = []
    seen: set[int] = set()

    def check_node(path: str, node: Any) -> None:
        if id(node) in seen:
            return
        seen.add(id(node))
        for param in getattr(node, "params", []):
            if _is_cliforge_injected(param):
                continue
            opts = set(getattr(param, "opts", ())) | set(
                getattr(param, "secondary_opts", ())
            )
            name = getattr(param, "name", None)
            if (
                _OUTPUT_OPTION in opts
                or _YES_OPTION in opts
                or _DISCOVER_OPTION in opts
                or name in _CLINFORGE_OPTION_NAMES
            ):
                label = str(name or sorted(opts))
                collisions.append(f"{path}: {label}" if path else label)

    def walk(path: str, node: TyperGroup) -> None:
        check_node(path, node)
        for name, child in node.commands.items():
            child_path = f"{path} {name}" if path else str(name)
            if isinstance(child, TyperGroup):
                walk(child_path, child)
            elif isinstance(child, TyperCommand):
                check_node(child_path, child)

    walk("", tree)
    return collisions


def _reject_descendant_collisions(group: TyperGroup) -> None:
    """Refuse nested collisions found during fresh invocation-tree construction.

    Runs before CLIForge option injection and descendant wrapping so a late
    native registration is rejected deterministically rather than producing
    INTERNAL_ERROR or silently hijacking a host option. The root group's own
    params are validated at CLIForge() construction and are not rechecked here
    (they already carry the injected CLIForge templates by this point).
    """
    collisions = _host_collisions(group)
    if collisions:
        raise CLIForgeConfigurationError(
            "CLIForge: host option collision with --output/--yes/--cliforge-discover: "
            + ", ".join(sorted(collisions))
        )


def _custom_classes(tree: TyperGroup) -> tuple[list[type[Any]], list[type[Any]]]:
    groups: list[type[Any]] = []
    commands: list[type[Any]] = []

    def walk(node: TyperGroup) -> None:
        if node.__class__ is not TyperGroup:
            groups.append(node.__class__)
        for child in node.commands.values():
            if isinstance(child, TyperGroup):
                if child.__class__ is not TyperGroup:
                    groups.append(child.__class__)
                walk(child)
            elif (
                isinstance(child, TyperCommand) and child.__class__ is not TyperCommand
            ):
                commands.append(child.__class__)

    walk(tree)
    return groups, commands


class CLIForge:
    """Wrap an existing Typer application with CLIForge lifecycle enforcement."""

    def __init__(
        self,
        app: typer.Typer,
        *,
        config: ExecutionConfig = _DEFAULT_CONFIG,
        version: str | None = None,
    ) -> None:
        _check_dependencies()
        if not isinstance(app, typer.Typer):
            raise CLIForgeConfigurationError(
                "CLIForge: app must be a typer.Typer instance."
            )
        self._app = app
        self._config = config
        self._version = version
        self._plans: dict[int, _CommandPlan] = {}
        self._validate_host()
        self._commit()

    def _plan_for(self, callback: Any) -> _CommandPlan:
        original = getattr(callback, "__wrapped__", callback)
        return (
            self._plans.get(id(original)) or self._plans.get(id(callback)) or _NO_PLAN
        )

    def _validate_host(self) -> None:
        app = self._app
        cls = _unwrap_default(app.info.cls)
        if cls is not None and (
            cls is _CliforgeGroup
            or (isinstance(cls, type) and issubclass(cls, _CliforgeGroup))
        ):
            raise CLIForgeConfigurationError(
                "CLIForge: application is already wrapped."
            )
        if cls is not None and not (
            isinstance(cls, type) and issubclass(cls, TyperGroup)
        ):
            raise CLIForgeConfigurationError(
                f"CLIForge: root class {cls!r} is not a TyperGroup subclass."
            )
        for command_info in app.registered_commands:
            command_cls = _unwrap_default(getattr(command_info, "cls", None))
            if command_cls is not None and not (
                isinstance(command_cls, type) and issubclass(command_cls, TyperCommand)
            ):
                raise CLIForgeConfigurationError(
                    f"CLIForge: custom command class {command_cls!r} is not a TyperCommand."
                )
        registered_callback = app.registered_callback
        if registered_callback is not None and _unwrap_default(
            getattr(registered_callback, "cls", None)
        ):
            raise CLIForgeConfigurationError(
                "CLIForge: root callback registered with cls= is not supported."
            )
        tree = get_group(app)
        collisions = _host_collisions(tree)
        if collisions:
            raise CLIForgeConfigurationError(
                "CLIForge: host option collision with --output/--yes/--cliforge-discover: "
                + ", ".join(sorted(collisions))
            )
        self._validated_tree = tree
        groups, commands = _custom_classes(tree)
        for group_cls in groups:
            if not issubclass(group_cls, TyperGroup):
                raise CLIForgeConfigurationError(
                    f"CLIForge: custom group class {group_cls.__name__} is not a TyperGroup."
                )
            composed = _combine_classes(_CliforgeGroup, group_cls)
            _probe_layout(group_cls, composed)
        for command_cls in commands:
            if not issubclass(command_cls, TyperCommand):
                raise CLIForgeConfigurationError(
                    f"CLIForge: custom command class {command_cls.__name__} "
                    "is not a TyperCommand."
                )
            composed = _combine_classes(_CliforgeLeaf, command_cls)
            _probe_layout(command_cls, composed)

        lone_cls: type[Any] | None = None
        if (
            len(app.registered_commands) == 1
            and registered_callback is None
            and not self._has_subgroups(tree)
        ):
            lone_cls = _unwrap_default(getattr(app.registered_commands[0], "cls", None))
            if lone_cls is not None:
                if not issubclass(lone_cls, TyperCommand):
                    raise CLIForgeConfigurationError(
                        f"CLIForge: custom lone command class {lone_cls.__name__} "
                        "is not a TyperCommand."
                    )
                composed = _combine_classes(_CliforgeLone, lone_cls)
                _probe_layout(lone_cls, composed)

        self._lone_cls = (
            _combine_classes(_CliforgeLone, lone_cls, fresh=True)
            if lone_cls is not None
            else None
        )
        if self._lone_cls is not None:
            _probe_layout(lone_cls or TyperCommand, self._lone_cls)
        self._root_cls = _combine_classes(_CliforgeGroup, cls, fresh=True)
        _probe_layout(cls or TyperGroup, self._root_cls)

    def _has_subgroups(self, tree: TyperGroup) -> bool:
        for child in tree.commands.values():
            if isinstance(child, TyperGroup) or any(
                isinstance(grandchild, TyperGroup)
                for grandchild in getattr(child, "commands", {}).values()
            ):
                return True
        return False

    def _commit(self) -> None:
        _attach(self._root_cls, "_cliforge_forge", self)
        _attach(self._root_cls, "_cliforge_config", self._config)
        # Discovery metadata (D-8/D-18) is stored on CLIForge-owned fresh
        # classes only; host objects, TyperInfo, and registrations are never
        # touched (mutation budget unchanged). Name and description are
        # derived from the validated host tree's Typer metadata.
        tree = self._validated_tree
        _attach(self._root_cls, "_cliforge_meta", _meta_for_tree(tree, self._version))
        if self._lone_cls is not None:
            _attach(
                self._lone_cls,
                "_cliforge_plan",
                self._plan_for(self._app.registered_commands[0].callback),
            )
            _attach(self._lone_cls, "_cliforge_config", self._config)
            _attach(
                self._lone_cls,
                "_cliforge_meta",
                _meta_for_tree(tree, self._version),
            )
            self._app.registered_commands[0].cls = self._lone_cls
        self._app.info.cls = self._root_cls

    def command(
        self,
        *,
        output_model: type[Any] | None = None,
        confirmation: ConfirmationSpec | None = None,
        cls: type[TyperCommand] | None = None,
        **kwargs: Any,
    ) -> Callable[[Callable[_P, _R]], Callable[_P, _R]]:
        plan = _CommandPlan(
            contract=OutputContract(output_model=output_model)
            if output_model
            else None,
            confirmation=confirmation,
        )
        if cls is not None:
            if not issubclass(cls, TyperCommand):
                raise CLIForgeConfigurationError(
                    f"CLIForge: custom command class {cls.__name__} is not a TyperCommand."
                )
            _probe_layout(cls, _combine_classes(_CliforgeLeaf, cls))

        def decorator(func: Callable[_P, _R]) -> Callable[_P, _R]:
            original = getattr(func, "__wrapped__", func)
            placeholder = typer.Typer(add_completion=False)
            placeholder.command(cls=cls, **kwargs)(func)
            inspection = get_group(placeholder)
            command = next(iter(inspection.commands.values()))
            for param in getattr(command, "params", []):
                opts = set(getattr(param, "opts", ())) | set(
                    getattr(param, "secondary_opts", ())
                )
                if (
                    _OUTPUT_OPTION in opts
                    or _YES_OPTION in opts
                    or _DISCOVER_OPTION in opts
                    or getattr(param, "name", None) in _CLINFORGE_OPTION_NAMES
                ):
                    raise CLIForgeConfigurationError(
                        "CLIForge: command option collides with --output/--yes/"
                        "--cliforge-discover."
                    )
            lone_candidate: type[Any] | None = None
            if (
                len(self._app.registered_commands) == 0
                and self._app.registered_callback is None
            ):
                lone_candidate = _combine_classes(_CliforgeLone, cls, fresh=True)
                _probe_layout(cls or TyperCommand, lone_candidate)
            self._app.command(cls=cls, **kwargs)(func)
            self._plans[id(original)] = plan
            self._plans[id(func)] = plan
            if lone_candidate is not None:
                _attach(lone_candidate, "_cliforge_plan", plan)
                _attach(lone_candidate, "_cliforge_config", self._config)
                # A lone command registered through CLIForge after adaptation
                # is the CLI invocation-root class for this application; it
                # carries the same stored discovery metadata as the committed
                # root class so CLI discovery resolves version/name/description
                # from the actual root class (D-8/D-18).
                _attach(
                    lone_candidate,
                    "_cliforge_meta",
                    _meta_for_tree(self._validated_tree, self._version),
                )
                self._app.registered_commands[0].cls = lone_candidate
            return func

        return decorator


def adapt_typer(
    app: typer.Typer,
    *,
    config: ExecutionConfig = _DEFAULT_CONFIG,
    version: str | None = None,
) -> CLIForge:
    """Convenience adapter returning a CLIForge wrapper."""
    return CLIForge(app, config=config, version=version)
