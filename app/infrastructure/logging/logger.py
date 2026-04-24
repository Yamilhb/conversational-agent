import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    """
    Configure structured logging for the entire application.

    Sets up the root logger to emit records to stdout using a consistent
    format that includes timestamp, level, logger name, and message.
    Call this once at application startup before any other module logs.

    Args:
        level: Minimum log level to capture (e.g. "INFO", "DEBUG").
    """
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

    # Clear existing handlers to prevent duplicate output in reload scenarios
    root_logger = logging.getLogger()
    root_logger.handlers.clear()

    # Write to stdout so the output is captured by container/cloud log drivers
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(log_format))

    root_logger.setLevel(level.upper())
    root_logger.addHandler(handler)

    # Suppress noisy third-party loggers that would otherwise flood the output
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # deepgram logger left at default level so SDK errors are visible


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger.

    Convenience factory so callers can use get_logger(__name__) without
    importing the standard logging module directly.

    Args:
        name: Typically __name__ from the calling module.

    Returns:
        A Logger instance tied to the given name.
    """
    return logging.getLogger(name)
