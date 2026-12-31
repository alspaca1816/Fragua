"""CLIForge process statuses; host commands may also use unreserved codes."""

from enum import IntEnum

__all__ = ["RESERVED_EXIT_CODES", "ExitCode"]


class ExitCode(IntEnum):
    SUCCESS = 0
    COMMAND_ERROR = 1
    USAGE_ERROR = 2
    USER_CANCELLED = 3
    CONFIRMATION_REQUIRED = 4
    OUTPUT_ERROR = 5
    UNSUPPORTED_OUTPUT = 6
    INTERNAL_ERROR = 10
    INTERRUPTED = 130


RESERVED_EXIT_CODES = frozenset({2, 3, 4, 5, 6, 10, 130})
