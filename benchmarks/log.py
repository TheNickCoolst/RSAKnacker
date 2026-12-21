"""Logging setup for the benchmark runner.

Info and debug messages go to stdout so existing terminal output stays in the
same stream. Warnings and errors go to stderr. ``--quiet`` raises the level to
WARNING, so only warnings and errors remain.
"""

from __future__ import annotations

import logging
import sys

LOGGER_NAME = "rsaknacker"
_LOGGER = logging.getLogger(LOGGER_NAME)


class _BelowWarning(logging.Filter):
    """Accept records below WARNING so stdout never mixes with stderr output."""

    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno < logging.WARNING


def get_logger() -> logging.Logger:
    """Return the shared runner logger."""
    return _LOGGER


def configure_logging(*, quiet: bool = False, verbose: bool = False) -> logging.Logger:
    """Configure the runner logger for the current process.

    ``quiet`` keeps only warnings and errors. ``verbose`` enables debug
    details. Without either flag, info messages are shown.
    """
    logger = _LOGGER
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
    logger.propagate = False
    if quiet:
        level = logging.WARNING
    elif verbose:
        level = logging.DEBUG
    else:
        level = logging.INFO
    logger.setLevel(level)

    formatter = logging.Formatter("%(message)s")
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(logging.DEBUG)
    stdout_handler.addFilter(_BelowWarning())
    stdout_handler.setFormatter(formatter)
    logger.addHandler(stdout_handler)

    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setLevel(logging.WARNING)
    stderr_handler.setFormatter(formatter)
    logger.addHandler(stderr_handler)
    return logger
