"""Routes for the DMC officer console: draft, check, approve; see reports and the AI log."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..container import Container
from ..models import AuditEntry, DmcReport, PublicWarning, Report, WarningText
from .deps import officer_only, services

router = APIRouter(prefix="/api/officer", dependencies=[Depends(officer_only)])
App = Annotated[Container, Depends(services)]


class DraftRequest(BaseModel):
    report_url: str | None = None  # a DMC report to draft from; None drafts from the live gauges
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
    if request.report_url:
        try:
            text = app.drafter.from_report(request.report_url, request.note)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return app.warnings.add_draft(text, request.report_url)
    return app.warnings.add_draft(app.drafter.from_gauges(request.note), "Irrigation Department gauges")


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


@router.get("/audit")
def audit(app: App) -> list[AuditEntry]:
    return app.audit.recent()
