import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_cors_origins_accept_comma_separated_environment_value(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://one.example, https://two.example")

    settings = Settings(_env_file=None)

    assert settings.cors_origins == ["https://one.example", "https://two.example"]


def test_production_rejects_wildcard_cors():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="production", cors_origins=["*"])
