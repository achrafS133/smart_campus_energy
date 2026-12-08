from __future__ import annotations

import logging


class StructuredLogger:
    def __init__(self, name: str) -> None:
        self._logger = logging.getLogger(name)

    def _log(self, level: int, msg: str, **kwargs: object) -> None:
        if kwargs:
            extra = " ".join(f"{k}={v}" for k, v in kwargs.items())
            self._logger.log(level, "%s %s", msg, extra)
        else:
            self._logger.log(level, "%s", msg)

    def debug(self, msg: str, **kwargs: object) -> None:
        self._log(logging.DEBUG, msg, **kwargs)

    def info(self, msg: str, **kwargs: object) -> None:
        self._log(logging.INFO, msg, **kwargs)

    def warning(self, msg: str, **kwargs: object) -> None:
        self._log(logging.WARNING, msg, **kwargs)

    def error(self, msg: str, **kwargs: object) -> None:
        self._log(logging.ERROR, msg, **kwargs)

    def critical(self, msg: str, **kwargs: object) -> None:
        self._log(logging.CRITICAL, msg, **kwargs)


def get_logger(name: str) -> StructuredLogger:
    return StructuredLogger(name)
