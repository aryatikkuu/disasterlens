"""The web server: the API under /api and /jobs, and the built web app at /.

Run locally with:  uvicorn app.main:app --reload
"""

from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from google.genai import errors as gemini_errors

from .ai.gemini import AiUnavailable
from .api import citizen, jobs, officer
from .config import Settings, load_settings
from .container import build


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    app = FastAPI(title="DisasterLens", description="A two-way flood warning line for Sri Lanka.")
    app.state.container = build(settings)
    app.add_middleware(GZipMiddleware)  # the flood maps and river history are large but compress well
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"]
    )

    @app.exception_handler(AiUnavailable)
    def ai_off(request: Request, error: AiUnavailable) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=503)

    @app.exception_handler(gemini_errors.APIError)
    def ai_failed(request: Request, error: gemini_errors.APIError) -> JSONResponse:
        return JSONResponse({"detail": f"The AI service did not answer: {error.message}"}, status_code=502)

    @app.exception_handler(httpx.HTTPError)
    def source_failed(request: Request, error: httpx.HTTPError) -> JSONResponse:
        busy = "A public data service is busy. Please try again in a few minutes."
        return JSONResponse({"detail": busy}, status_code=502)

    for module in (citizen, officer, jobs):
        app.include_router(module.router)
    if Path(settings.web_dir).is_dir():
        app.mount("/", StaticFiles(directory=settings.web_dir, html=True), name="web")
    return app


app = create_app()
