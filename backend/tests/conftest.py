"""Tests run on an in-memory database with the AI switched off, and never touch real keys."""

import os

os.environ["SQLITE_PATH"] = ":memory:"
KEYS_AND_HOSTED_SETTINGS = (
    "GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI", "OFFICER_KEY", "STORE", "COLLECT_EVERY_MINUTES"
)
for name in KEYS_AND_HOSTED_SETTINGS:
    os.environ.pop(name, None)
