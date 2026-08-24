"""Central logging — ALWAYS use get_logger(<module_name>); never print().

Every log line is tagged with the owning module's name:
    2026-01-01 12:00:00,000 | INFO     | [patient_service] fetched 10 rows
"""

import logging
import sys

from app.config.settings import settings

_CONFIGURED = False
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(message)s"


def _configure_root_logger() -> None:
    """Configure the root logger exactly once per process."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root = logging.getLogger()
    root.setLevel(settings.LOG_LEVEL.upper())
    root.addHandler(handler)
    _CONFIGURED = True


class ModuleTaggedLogger(logging.LoggerAdapter):
    """Prefixes every log line with the owning module's name."""

    def process(self, msg: str, kwargs: dict) -> tuple[str, dict]:
        return f"[{self.extra['module_name']}] {msg}", kwargs


def get_logger(module_name: str) -> ModuleTaggedLogger:
    """Return a logger whose every line is tagged with `module_name`.

    Usage: logger = get_logger("patient_service")
    """
    _configure_root_logger()
    return ModuleTaggedLogger(logging.getLogger(module_name), {"module_name": module_name})
