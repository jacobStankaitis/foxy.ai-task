import json
import logging
import sys
from logging.handlers import RotatingFileHandler


class JSONFormatter(logging.Formatter):
    """
    Custom JSON log formatter class that formats log records into JSON format.
    """

    def format(self, record: logging.LogRecord) -> str:
        """
        Formats the log record into a JSON string.

        Args:
            record (logging.LogRecord): The log record object.

        Returns:
            str: The formatted JSON string of the log record.
        """
        log_record = {
            "time": self.formatTime(record, self.datefmt),
            "name": record.name,
            "level": record.levelname,
            "message": record.getMessage(),
            "filename": record.filename,
            "lineno": record.lineno,
        }
        if record.exc_info:
            log_record["trace"] = self.formatException(record.exc_info)
        return json.dumps(log_record)


def get_logger_numeric_level(log_level: str) -> int:
    """
    Converts a string log level to its corresponding numeric level.

    Args:
        log_level (str): The log level as a string (e.g., 'DEBUG', 'INFO').

    Returns:
        int: The numeric logging level (e.g., 10 for DEBUG, 20 for INFO).

    Raises:
        ValueError: If the provided log level is not valid.
    """
    numeric_level = getattr(logging, log_level.upper(), None)
    if not isinstance(numeric_level, int):
        raise ValueError(f"Invalid log level: {log_level}")
    return numeric_level


def setup_logger(log_to_json: bool = False) -> logging.Logger:
    """
    Sets up the logger with either JSON or plain text formatting, and rotating file handler.

    Args:
        log_to_json (bool): If True, logs will be formatted in JSON. Defaults to False.

    Returns:
        logging.Logger: Configured logger instance.
    """
    logger = logging.getLogger(__name__)
    logger.setLevel("DEBUG")

    if logger.hasHandlers():
        logger.handlers.clear()

    stream_handler = logging.StreamHandler(sys.stdout)
    rotating_file_handler = RotatingFileHandler(
        "app.log", maxBytes=5000000, backupCount=5
    )

    formatter = (
        JSONFormatter()
        if log_to_json
        else logging.Formatter(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s [%(filename)s:%(lineno)d]",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    stream_handler.setFormatter(formatter)
    rotating_file_handler.setFormatter(formatter)

    logger.addHandler(stream_handler)
    logger.addHandler(rotating_file_handler)

    return logger
