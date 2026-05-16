"""
logger.py — Structured JSON logging middleware
Emits lines matching the evaluation service format:
  {"stack": "backend", "level": "...", "package": "...", "message": "..."}
"""

import json
import time
import logging
import functools
from datetime import datetime, timezone


class StructuredFormatter(logging.Formatter):
    LEVEL_MAP = {
        logging.DEBUG:    "debug",
        logging.INFO:     "info",
        logging.WARNING:  "warning",
        logging.ERROR:    "error",
        logging.CRITICAL: "critical",
    }

    _SKIP = {
        "args", "asctime", "created", "exc_info", "exc_text", "filename",
        "funcName", "id", "levelname", "levelno", "lineno", "module",
        "msecs", "message", "msg", "name", "pathname", "process",
        "processName", "relativeCreated", "stack_info", "thread", "threadName",
    }

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "stack":     "backend",
            "level":     self.LEVEL_MAP.get(record.levelno, "info"),
            "package":   record.name,
            "message":   record.getMessage(),
        }
        for k, v in record.__dict__.items():
            if k not in self._SKIP:
                payload[k] = v
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def get_logger(package: str) -> logging.Logger:
    logger = logging.getLogger(package)
    if not logger.handlers:
        h = logging.StreamHandler()
        h.setFormatter(StructuredFormatter())
        logger.addHandler(h)
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
    return logger


def http_get(url: str, logger: logging.Logger, **kwargs):
    import requests as _requests
    logger.info("HTTP GET request", extra={"url": url})
    t0 = time.perf_counter()
    response = _requests.get(url, **kwargs)
    ms = round((time.perf_counter() - t0) * 1000, 2)
    level = logging.INFO if response.status_code < 400 else logging.ERROR
    logger.log(level, "HTTP GET response",
               extra={"url": url, "status_code": response.status_code, "elapsed_ms": ms})
    response.raise_for_status()
    return response


def http_post(url: str, logger: logging.Logger, **kwargs):
    import requests as _requests
    logger.info("HTTP POST request", extra={"url": url})
    t0 = time.perf_counter()
    response = _requests.post(url, **kwargs)
    ms = round((time.perf_counter() - t0) * 1000, 2)
    level = logging.INFO if response.status_code < 400 else logging.ERROR
    logger.log(level, "HTTP POST response",
               extra={"url": url, "status_code": response.status_code, "elapsed_ms": ms})
    response.raise_for_status()
    return response


def log_timing(logger: logging.Logger = None, package: str = "timer"):
    def decorator(func):
        _log = logger or get_logger(package)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            _log.info(f"Starting {func.__name__}")
            t0 = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                ms = round((time.perf_counter() - t0) * 1000, 2)
                _log.info(f"Finished {func.__name__}", extra={"elapsed_ms": ms})
                return result
            except Exception as exc:
                ms = round((time.perf_counter() - t0) * 1000, 2)
                _log.error(f"Failed {func.__name__}: {exc}",
                           exc_info=True, extra={"elapsed_ms": ms})
                raise
        return wrapper
    return decorator