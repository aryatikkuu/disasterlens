"""Tests run on an in-memory database with the AI switched off, and never touch real keys."""

import os

os.environ["SQLITE_PATH"] = ":memory:"
for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI", "OFFICER_KEY"):
    os.environ.pop(name, None)
