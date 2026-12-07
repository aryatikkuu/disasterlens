"""Serves the built web app."""

from pathlib import Path

from fastapi import Response
from fastapi.staticfiles import StaticFiles

FOREVER = "public, max-age=31536000, immutable"
CHECK_FIRST = "no-cache"  # the browser asks whether it changed, so a new version shows at once


class WebFiles(StaticFiles):
    """Tells browsers what to keep. Files under _next/static are named after what is in them, so they never
    change and are downloaded only once."""

    def file_response(self, full_path: str | Path, *args, **kwargs) -> Response:
        response = super().file_response(full_path, *args, **kwargs)
        response.headers["Cache-Control"] = FOREVER if "/_next/static/" in Path(full_path).as_posix() else CHECK_FIRST
        return response
