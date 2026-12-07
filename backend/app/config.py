"""All settings, read once from environment variables."""

import os
from dataclasses import dataclass
from typing import Literal

LANGUAGES = {"en": "English", "si": "Sinhala", "ta": "Tamil"}
Language = Literal["en", "si", "ta"]

# National emergency numbers, shown on every page and given by the AI in any emergency.
HOTLINES = {
    "117": "Disaster Management Centre",
    "119": "Police emergency",
    "1990": "Suwa Seriya ambulance",
    "110": "Fire and rescue",
}


@dataclass(frozen=True)
class Settings:
    store: str  # "sqlite" on a laptop, "postgres" on Render, "firestore" on Google Cloud
    sqlite_path: str
    database_url: str  # the Postgres address, when store is "postgres"
    gemini_model: str
    gemini_backup_model: str  # answers when the first is busy or over its limit
    gemini_speech_model: str  # reads warnings aloud
    ai_enabled: bool  # False when no Gemini key is set: the data still works
    maps_key: str  # Google Maps key for nearest help; empty uses OpenStreetMap
    officer_key: str  # empty means officer and job routes are open (local use only)
    web_dir: str  # the built web app, served at /
    collect_every_minutes: int  # run the collect job inside the app; 0 leaves it to an outside timer
    cors_origins: list[str]


def load_settings() -> Settings:
    """Build the settings from the environment, with local defaults."""
    env = os.environ
    return Settings(
        store=env.get("STORE", "sqlite"),
        sqlite_path=env.get("SQLITE_PATH", "disasterlens.db"),
        database_url=env.get("DATABASE_URL", ""),
        gemini_model=env.get("GEMINI_MODEL", "gemini-4-hydrogen"),
        gemini_backup_model=env.get("GEMINI_BACKUP_MODEL", "gemini-3.5-flash-lite"),
        gemini_speech_model=env.get("GEMINI_SPEECH_MODEL", "gemini-3.8-flash-tts"),
        ai_enabled=any(
            env.get(name)
            for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI")
        ),
        maps_key=env.get("GOOGLE_MAPS_API_KEY", ""),
        officer_key=env.get("OFFICER_KEY", ""),
        web_dir=env.get("WEB_DIR", "../web/out"),
        collect_every_minutes=int(env.get("COLLECT_EVERY_MINUTES", "0")),
        cors_origins=env.get("CORS_ORIGINS", "http://localhost:3000").split(","),
    )
