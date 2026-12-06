"""Settings loaded from environment variables (Twelve-Factor config)."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    env: str
    log_level: str
    data_dir: str
    database_url: str
    ask_database_url: str
    api_key: str
    anthropic_api_key: str
    llm_model: str


def load_settings() -> Settings:
    """Read settings from the environment, with safe defaults for local dev."""
    return Settings(
        env=os.getenv("SHOPPULSE_ENV", "dev"),
        log_level=os.getenv("SHOPPULSE_LOG_LEVEL", "INFO").upper(),
        data_dir=os.getenv("SHOPPULSE_DATA_DIR", "data"),
        database_url=os.getenv("DATABASE_URL", "sqlite:///data/shoppulse.db"),
        # Optional read-only credentials used only by /ask (defence in depth)
        ask_database_url=os.getenv("ASK_DATABASE_URL", ""),
        api_key=os.getenv("SHOPPULSE_API_KEY", "dev-key-change-me"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        llm_model=os.getenv("SHOPPULSE_LLM_MODEL", "claude-sonnet-5-5"),
    )
