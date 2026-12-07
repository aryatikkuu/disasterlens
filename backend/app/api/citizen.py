"""Routes for the public app. No logins; only what a report needs is stored."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from google.genai import types
from pydantic import BaseModel, Field

from ..ai.citizen import FamilyPlan, Household, RumourVerdict
from ..config import HOTLINES, Language
from ..container import Container
from ..hazards import UNKNOWN
from ..models import (
    FloodArea, GaugeHistory, GaugeStatus, HelpPlace, MetWarning, ModelledFlood, Outlook, Place, PlaceStatus, Replay,
    Report, new_id, now,
)
from ..services.replay import ditwah
from .deps import Point, services

router = APIRouter(prefix="/api")
App = Annotated[Container, Depends(services)]


class AskForm(Point):
    session_id: str = Field(max_length=64)
    question: str = Field(default="", max_length=500)
    language: Language = "en"


class RumourRequest(Point):
    claim: str = Field(min_length=3, max_length=500)
    language: Language = "en"


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1500)


class ReportRequest(Point):
    text: str = Field(default="", max_length=500)
    sos: bool = False
    people: int | None = Field(default=None, ge=1, le=500)
    photo: str | None = Field(default=None, max_length=1_500_000)  # a small JPEG data URL


class PlanRequest(Point):
    household: Household
    language: Language = "en"


@router.get("/info")
def info(app: App) -> dict:
    """The hazard's warning levels and the emergency numbers, for the legend and footer."""
    hazard = app.hazard
    return {
        "hazard": {
            "name": hazard.name,
            "levels": hazard.levels,
            "headlines": hazard.headlines,  # what each level means, e.g. "Be ready"
            "met_events": hazard.met_events,  # the Met warnings that matter for this hazard
            "unknown": UNKNOWN,
        },
        "hotlines": [{"number": number, "name": name} for number, name in HOTLINES.items()],
        "ai_enabled": app.settings.ai_enabled,
    }


@router.get("/gauges")
def gauges(app: App) -> list[GaugeStatus]:
    return app.rivers.current()


@router.get("/gauges/history")
def history(app: App, days: Annotated[int, Query(ge=1, le=30)] = 30) -> list[GaugeHistory]:
    """Every gauge every 3 hours, for the map's time slider and the place chart."""
    return app.rivers.history(days)


@router.get("/outlook")
def outlook(app: App) -> Outlook | None:
    """The rain in the next 24 hours, and which rivers may reach Alert level. Estimates, not official warnings."""
    return app.outlook.current()


@router.get("/replay")
def replay() -> Replay:
    """Cyclone Ditwah's real river readings, to watch on the map."""
    return ditwah()


@router.get("/flood-areas")
def flood_areas(app: App) -> list[FloodArea]:
    """Where past floods reached on each river, from official flood maps. Not a forecast."""
    return app.flood_maps.all()


@router.get("/flood-model")
def flood_model(app: App, point: Annotated[Point, Query()]) -> ModelledFlood:
    """Where a modelled 1-in-100-year flood could reach around a point. For rivers without an
    official flood map; it is a computer model, not an official map."""
    return app.flood_model.around(point.lat, point.lon)


@router.get("/met-warnings")
def met_warnings(app: App) -> list[MetWarning]:
    """The Department of Meteorology's warnings in force now, with their areas, for the maps. While
    the Department's feed is busy, the saved copies are used."""
    return app.met_archive.in_force()


@router.get("/met-warnings/history")
def met_history(app: App, days: Annotated[int, Query(ge=1, le=30)] = 30) -> list[MetWarning]:
    """Saved Met warnings in force at any time in the last `days`, for the map's slider. They
    start on the day the collect job first ran, as the Department's feed keeps no history."""
    return app.met_archive.history(days)


@router.get("/place")
def place(app: App, point: Annotated[Point, Query()]) -> PlaceStatus:
    return app.places.status(point.lat, point.lon)


@router.get("/help")
def help_nearby(app: App, point: Annotated[Point, Query()]) -> list[HelpPlace]:
    return app.places.help(point.lat, point.lon)


@router.get("/search")
def search(app: App, q: Annotated[str, Query(min_length=2, max_length=100)]) -> list[Place]:
    return app.geocoder.search(q)


@router.post("/ask")
async def ask(
    app: App, form: Annotated[AskForm, Form()], audio: UploadFile | None = File(default=None)
) -> dict:
    """A typed question, or a voice note in any of the three languages."""
    voice = None
    if audio:
        mime_type = (audio.content_type or "audio/webm").split(";")[0]  # "audio/webm;codecs=opus" -> "audio/webm"
        voice = types.Part.from_bytes(data=await audio.read(), mime_type=mime_type)
    answer = await app.assistant.ask(form.session_id, form.question, form.lat, form.lon, form.language, voice)
    return {"answer": answer}


@router.post("/speech")
def speech(app: App, request: SpeechRequest) -> Response:
    """Reads a text on screen aloud, for people who can't read it."""
    return Response(app.gemini.speak(request.text), media_type="audio/wav")


@router.post("/rumour")
def rumour(app: App, request: RumourRequest) -> RumourVerdict:
    status = app.places.status(request.lat, request.lon)
    return app.citizen.check_rumour(request.claim, status, request.language)


@router.post("/family-plan")
def family_plan(app: App, request: PlanRequest) -> FamilyPlan:
    status = app.places.status(request.lat, request.lon)
    return app.citizen.family_plan(request.household, status, request.language)


@router.post("/reports")
def report(app: App, request: ReportRequest) -> Report:
    """A photo of flooding or an SOS. The photo is checked by the AI for officers."""
    saved = app.reports.add(Report(id=new_id(), time=now(), **request.model_dump()))
    return saved.model_copy(update={"photo": None})  # no need to send the photo back


@router.get("/reports/{report_id}")
def report_seen(app: App, report_id: str) -> dict:
    """Whether an officer has seen a report, for the person who sent it."""
    try:
        return {"seen": app.reports.get(report_id).seen_at is not None}
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Your report is no longer saved. Please send it again.") from error
