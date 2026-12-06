from shoppulse.config import load_settings


def test_defaults(monkeypatch):
    for var in ("SHOPPULSE_ENV", "SHOPPULSE_LOG_LEVEL", "SHOPPULSE_DATA_DIR", "DATABASE_URL"):
        monkeypatch.delenv(var, raising=False)
    settings = load_settings()
    assert settings.env == "dev"
    assert settings.log_level == "INFO"
    assert settings.database_url == "sqlite:///data/shoppulse.db"


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("SHOPPULSE_ENV", "prod")
    monkeypatch.setenv("SHOPPULSE_LOG_LEVEL", "debug")
    settings = load_settings()
    assert settings.env == "prod"
    assert settings.log_level == "DEBUG"
