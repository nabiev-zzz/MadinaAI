"""Centralized rotating logs with best-effort secret redaction."""
from __future__ import annotations

import logging
import logging.handlers
import re
import sys
import threading
import traceback
from pathlib import Path


_SECRET_PATTERNS = (
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+"),
    re.compile(
        r"(?i)(api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret|authorization)"
        r"(\s*[:=]\s*)([^\s,;]+)"
    ),
)


def redact_secrets(value: str) -> str:
    """Redact common credential assignments before they reach a log sink."""
    result = str(value)
    for pattern in _SECRET_PATTERNS:
        result = pattern.sub(lambda match: match.group(1) + match.group(2) + "[REDACTED]"
                             if match.lastindex and match.lastindex >= 3
                             else match.group(1) + "[REDACTED]", result)
    return result


class SecretRedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            record.msg = redact_secrets(record.getMessage())
            record.args = ()
            if record.exc_info:
                record.exc_text = redact_secrets(
                    "".join(traceback.format_exception(*record.exc_info))
                )
                record.exc_info = None
        except Exception:
            record.msg = "Log yozuvidagi maxfiy ma'lumotni filtrlash xatosi."
            record.args = ()
            record.exc_info = None
        return True


def configure_logging(project_root: str | Path) -> logging.Logger:
    """Configure console + rotating file logs without recording chat content."""
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for handler in list(root.handlers):
        root.removeHandler(handler)
        try:
            handler.close()
        except Exception:
            pass

    log_dir = Path(project_root) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    redactor = SecretRedactionFilter()

    file_handler = logging.handlers.RotatingFileHandler(
        log_dir / "madina.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(redactor)
    root.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(redactor)
    root.addHandler(console_handler)

    logger = logging.getLogger("madina")
    logger.info("Logging tizimi ishga tushdi.")

    def handle_main_exception(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        logger.critical(
            "Asosiy oqimda ushlanmagan xato.",
            exc_info=(exc_type, exc_value, exc_tb),
        )

    def handle_thread_exception(args):
        logger.error(
            "Fon oqimida ushlanmagan xato (%s).",
            getattr(args.thread, "name", "unknown"),
            exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
        )

    sys.excepthook = handle_main_exception
    threading.excepthook = handle_thread_exception
    return logger
