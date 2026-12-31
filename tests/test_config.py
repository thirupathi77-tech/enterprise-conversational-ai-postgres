import pytest

from app.config import ConfigError, Settings


def test_local_defaults(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    for name in ("SOURCE_DATABASE_URL", "APP_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings.from_env()
    assert settings.app_env == "local"
    assert settings.approved_schemas == ("collections",)
    assert "change-me" not in repr(settings)  # secrets stay out of repr/logs


def test_org_requires_real_secrets(monkeypatch):
    monkeypatch.setenv("APP_ENV", "org")
    monkeypatch.delenv("SOURCE_DATABASE_URL", raising=False)
    monkeypatch.delenv("APP_DATABASE_URL", raising=False)
    with pytest.raises(ConfigError):
        Settings.from_env()


def test_org_rejects_placeholder_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "org")
    monkeypatch.setenv("SOURCE_DATABASE_URL", "postgresql://u:change-me@db/x")
    monkeypatch.setenv("APP_DATABASE_URL", "postgresql://u:real@db/y")
    with pytest.raises(ConfigError):
        Settings.from_env()
