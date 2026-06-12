import tempfile
from pathlib import Path

import pytest
import yaml

from src.config.settings import ConfigManager


class TestConfigManager:
    def test_default_config(self):
        config = ConfigManager()
        assert config.get("app.name") == "Outlook-WhatsApp Bridge"
        assert config.get("app.version") == "1.0.0"
        assert config.get("database.type") == "sqlite"
        assert config.get("outlook.poll_interval_seconds") == 10

    def test_get_with_default(self):
        config = ConfigManager()
        result = config.get("non.existent.key", "fallback")
        assert result == "fallback"

    def test_set_and_get(self):
        config = ConfigManager()
        config.set("test.key", "value123")
        assert config.get("test.key") == "value123"

    def test_nested_get(self):
        config = ConfigManager()
        assert config.get("whatsapp.web.headless") is False
        assert config.get("tickets.prefix") == "TKT"
