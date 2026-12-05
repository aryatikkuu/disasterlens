"""All settings, read once from environment variables."""

import os
from dataclasses import dataclass

LANGUAGES = {"en": "English", "si": "Sinhala", "ta": "Tamil"}


@dataclass(frozen=True)
class Settings:
    store: str  # "sqlite" on a laptop, "firestore" on Google Cloud
    sqlite_path: str
    gemini_model: str
    ai_enabled: bool  # False when no Gemini key is set: the data still works
    officer_key: str  # empty means officer and job routes are open (local use only)
    web_dir: str  # the built web app, served at /
    cors_origins: list[str]


def load_settings() -> Settings:
    """Build the settings from the environment, with local defaults."""
    env = os.environ
    return Settings(
        store=env.get("STORE", "sqlite"),
        sqlite_path=env.get("SQLITE_PATH", "disasterlens.db"),
        gemini_model=env.get("GEMINI_MODEL", "gemini-4-hydrogen"),
        ai_enabled=any(
            env.get(name)
            for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI")
        ),
        officer_key=env.get("OFFICER_KEY", ""),
        web_dir=env.get("WEB_DIR", "../web/out"),
        cors_origins=env.get("CORS_ORIGINS", "http://localhost:3000").split(","),
    )
