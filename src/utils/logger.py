import sys
from pathlib import Path
from typing import Optional

from loguru import logger

from src.config.settings import ConfigManager


class LoggerService:
    _instance: Optional["LoggerService"] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_initialized") and self._initialized:
            return
        self._initialized = True
        self._config = ConfigManager()
        self.setup()

    def setup(self):
        logger.remove()

        config = self._config
        level = config.get("logging.level", "DEBUG")
        log_format = config.get(
            "logging.format",
            "{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | {name}:{function}:{line} | {message}",
        )

        logger.add(
            sys.stdout,
            level=level,
            format=log_format,
            colorize=True,
        )

        log_file = config.get("logging.file", "logs/bridge.log")
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        max_bytes = config.get("logging.max_bytes", 10 * 1024 * 1024)
        backup_count = config.get("logging.backup_count", 5)
        logger.add(
            str(log_path),
            level=level,
            format=log_format,
            rotation=max_bytes,
            retention=backup_count,
            compression="zip",
            enqueue=True,
        )

        logger.debug("LoggerService initialized")

    def get_logger(self, name: str = __name__):
        return logger.bind(name=name)


logger_service = LoggerService()
