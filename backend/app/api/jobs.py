"""Routes an outside timer (such as Cloud Scheduler) calls to keep the river data, Met warnings and
outlook fresh. Hosts without one set COLLECT_EVERY_MINUTES instead, and the app runs these jobs itself."""

from typing import Annotated

from fastapi import APIRouter, Depends

from ..container import Container
from .deps import officer_only, services

router = APIRouter(prefix="/jobs", dependencies=[Depends(officer_only)])
App = Annotated[Container, Depends(services)]


@router.post("/collect")
def collect(app: App) -> dict:
    """Run every 15 minutes: save the latest gauge readings and Met warnings, and work out the outlook."""
    return app.collector.collect()


@router.post("/backfill")
def backfill(app: App) -> dict:
    """Run once: load the last month of readings."""
    return app.collector.backfill()
