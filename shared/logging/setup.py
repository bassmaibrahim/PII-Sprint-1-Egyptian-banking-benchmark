"""Logging configuration shared by all scripts."""
from __future__ import annotations

import logging as _logging
import sys


def get_logger(name: str, level: int = _logging.INFO) -> _logging.Logger:
    """Return a logger with a single stream handler (idempotent)."""
    logger = _logging.getLogger(name)
    if not logger.handlers:
        handler = _logging.StreamHandler(sys.stdout)
        handler.setFormatter(_logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger
