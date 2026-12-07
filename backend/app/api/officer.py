"""Routes for the DMC officer console: draft, check, approve; answer people; see reports and the AI log."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..container import Container
from ..models import AuditEntry, DmcReport, PublicWarning, Report, Topic, WarningText
from .deps import officer_only, services

router = APIRouter(prefix="/api/officer", dependencies=[Depends(officer_only)])
App = Annotated[Container, Depends(services)]


class DraftRequest(BaseModel):
    source: Literal["gauges", "outlook", "report"] = "gauges"
    report_url: str = ""  # the DMC report to draft from
    note: str = Field(default="", max_length=500)


class AnswerRequest(BaseModel):
    topic: Topic
    note: str = Field(default="", max_length=500)


class ApproveRequest(BaseModel):
    officer: str = Field(min_length=2, max_length=80)
    text: WarningText  # as the officer edited it


@router.get("/dmc")
def dmc_reports(app: App, kind: Literal["river", "situation", "weather", "landslide"] = "river") -> list[DmcReport]:
    return app.dmc.latest(kind)


@router.post("/drafts")
def draft(app: App, request: DraftRequest) -> PublicWarning:
    """Ask Gemini for a three-language draft. It is saved as a draft, not sent."""
    drafter, note = app.drafter, request.note
    try:
        match request.source:
            case "report":
                made = drafter.from_report(request.report_url, note)
            case "outlook":
                made = drafter.from_outlook(note)
            case "gauges":
                made = drafter.from_gauges(note)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return app.warnings.add_draft(made)


@router.post("/topics")
def topics(app: App) -> list[Topic]:
    """Ask Gemini to sort what people asked in the last two days into topics."""
    return app.listener.topics()


@router.post("/answers")
def answer(app: App, request: AnswerRequest) -> PublicWarning:
    """Ask Gemini for a three-language answer to a topic. It is saved as a draft, not sent."""
    return app.warnings.add_draft(app.drafter.answer(request.topic, request.note))


@router.post("/warnings/{warning_id}/approve")
def approve(app: App, warning_id: str, request: ApproveRequest) -> PublicWarning:
    """Publish a draft to citizens, with the officer's edits and name."""
    try:
        return app.warnings.approve(warning_id, request.officer, request.text)
    except KeyError as error:
        raise HTTPException(status_code=404, detail="No such warning.") from error


@router.get("/warnings")
def warnings(app: App) -> list[PublicWarning]:
    return app.warnings.recent()


@router.get("/reports")
def reports(app: App) -> list[Report]:
    return app.reports.recent()


@router.post("/reports/{report_id}/seen")
def seen(app: App, report_id: str) -> Report:
    """Tell the person who sent a report that an officer has seen it."""
    try:
        return app.reports.mark_seen(report_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail="No such report.") from error


@router.get("/audit")
def audit(app: App) -> list[AuditEntry]:
    return app.audit.recent()
