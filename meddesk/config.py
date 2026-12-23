"""Settings, read from environment variables or Streamlit secrets.

Never put keys in the code. Locally, copy `.streamlit/secrets.toml.example`
to `.streamlit/secrets.toml` (git ignores it). On Streamlit Cloud, paste the
same values in the app's Secrets settings.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _get(name: str, default: str | None = None) -> str | None:
    """Environment variable first, then Streamlit secrets, then the default."""
    if name in os.environ:
        return os.environ[name]
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:  # no Streamlit, or no secrets file
        pass
    return default


@dataclass(frozen=True)
class Settings:
    database_url: str
    llm_provider: str          # "mock" or "hosted"
    llm_base_url: str | None   # OpenAI-compatible endpoint for the hosted model
    llm_model: str | None
    llm_api_key: str | None
    llm_timeout_s: float
    target_error: float        # promised error among automatic answers (A3)
    delta: float               # allowed chance of breaking that promise (COIN)
    min_calibration: int       # verified answers needed before leaving shadow mode
    pharmacist_password: str


def load_settings() -> Settings:
    return Settings(
        database_url=_get("DATABASE_URL", "sqlite:///meddesk.db"),
        llm_provider=_get("LLM_PROVIDER", "mock"),
        llm_base_url=_get("LLM_BASE_URL"),
        llm_model=_get("LLM_MODEL"),
        llm_api_key=_get("LLM_API_KEY"),
        llm_timeout_s=float(_get("LLM_TIMEOUT_S", "20")),
        target_error=float(_get("TARGET_ERROR", "0.10")),
        delta=float(_get("DELTA", "0.05")),
        min_calibration=int(_get("MIN_CALIBRATION", "1000")),
        pharmacist_password=_get("PHARMACIST_PASSWORD", "claire"),
    )
