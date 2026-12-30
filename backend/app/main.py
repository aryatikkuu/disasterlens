"""The web server: the API under /api and /jobs, and the built web app at /.

Run locally with:  uvicorn app.main:app --reload
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import httpx2
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from google.genai import errors as gemini_errors

from .ai.gemini import AiFailed, AiUnavailable
from .api import citizen, jobs, officer
from .config import Settings, load_settings
from .container import Container, build
from .services.data_timer import DataTimer
from .store import NotSaved
from .web import WebFiles

AI_BUSY = "The AI is busy right now. Try again in a minute, or call 117 to ask."

log = logging.getLogger("uvicorn.error")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    container = build(settings)
    app = FastAPI(
        title="DisasterLens",
        description="A two-way flood warning line for Sri Lanka.",
        lifespan=_with_timer(container),
    )
    app.state.container = container
    app.add_middleware(GZipMiddleware)  # the flood maps and river history are large but compress well
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"]
    )

    @app.exception_handler(NotSaved)
    def not_saved(request: Request, error: NotSaved) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=404)

    @app.exception_handler(AiUnavailable)
    def ai_off(request: Request, error: AiUnavailable) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=503)

    @app.exception_handler(AiFailed)
    def ai_failed(request: Request, error: AiFailed) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=503)  # some hosts replace what a 502 says

    @app.exception_handler(gemini_errors.APIError)
    def gemini_failed(request: Request, error: gemini_errors.APIError) -> JSONResponse:
        log.warning("Gemini failed: %s", error)
        return ai_failed(request, AiFailed(AI_BUSY))

    @app.exception_handler(httpx2.TransportError)
    def gemini_too_slow(request: Request, error: httpx2.TransportError) -> JSONResponse:
        log.warning("Gemini did not answer: %r", error)
        return ai_failed(request, AiFailed(AI_BUSY))

    @app.exception_handler(httpx.HTTPError)
    def source_failed(request: Request, error: httpx.HTTPError) -> JSONResponse:
        busy = "A public data service is busy. Please try again in a few minutes."
        return JSONResponse({"detail": busy}, status_code=503)

    for module in (citizen, officer, jobs):
        app.include_router(module.router)
    if Path(settings.web_dir).is_dir():
        app.mount("/", WebFiles(directory=settings.web_dir, html=True), name="web")
    return app


def _with_timer(container: Container):
    """Start the in-app collect timer when the server starts, if the settings ask for one."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        minutes = container.settings.collect_every_minutes
        if minutes:
            DataTimer(container.collector, minutes).start()
        yield

    return lifespan


app = create_app()
