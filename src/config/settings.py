import os
from pathlib import Path
from typing import Any, Dict, Optional
import yaml


class ConfigManager:
    _instance: Optional["ConfigManager"] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, config_path: Optional[str] = None):
        if hasattr(self, "_initialized") and self._initialized:
            return
        self._initialized = True
        self._config: Dict[str, Any] = {}
        self._config_path = config_path or os.getenv(
            "CONFIG_PATH",
            str(Path(__file__).resolve().parent.parent.parent / "src" / "config" / "config.yaml"),
        )
        self.load()

    def load(self):
        path = Path(self._config_path)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = self._defaults()
            self.save()

    def save(self):
        path = Path(self._config_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True)

    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default

    def set(self, key: str, value: Any):
        keys = key.split(".")
        target = self._config
        for k in keys[:-1]:
            if k not in target:
                target[k] = {}
            target = target[k]
        target[keys[-1]] = value
        self.save()

    @property
    def all(self) -> Dict[str, Any]:
        return self._config

    @staticmethod
    def _defaults() -> Dict[str, Any]:
        return {
            "app": {
                "name": "Outlook-WhatsApp Bridge",
                "version": "1.0.0",
                "environment": "development",
                "debug": True,
            },
            "outlook": {
                "poll_interval_seconds": 10,
                "auto_reconnect": True,
                "max_reconnect_attempts": 5,
                "reconnect_delay_seconds": 5,
                "folder": "INBOX",
                "mark_as_read": True,
            },
            "whatsapp": {
                "provider": "web",
                "web": {
                    "headless": False,
                    "user_data_dir": "data/whatsapp_profile",
                    "timeout_seconds": 60,
                    "qr_timeout_seconds": 120,
                },
                "business_api": {
                    "api_url": "",
                    "api_token": "",
                    "phone_number_id": "",
                    "webhook_secret": "",
                },
            },
            "database": {
                "type": "sqlite",
                "sqlite_path": "data/bridge.db",
                "postgresql": {
                    "host": "localhost",
                    "port": 5432,
                    "database": "outlook_bridge",
                    "username": "postgres",
                    "password": "",
                },
                "pool_size": 5,
                "echo": False,
            },
            "logging": {
                "level": "DEBUG",
                "file": "logs/bridge.log",
                "max_bytes": 10485760,
                "backup_count": 5,
                "format": "{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | {name}:{function}:{line} | {message}",
            },
            "tickets": {
                "prefix": "TKT",
                "initial_number": 1,
                "auto_close_days": 7,
            },
            "notifications": {
                "enabled": True,
                "on_error": True,
                "on_reconnect": True,
            },
        }
