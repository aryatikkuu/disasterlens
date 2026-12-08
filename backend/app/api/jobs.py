"""Routes an outside timer (such as Cloud Scheduler) calls to keep the river data, official
warnings and outlook fresh. Hosts without one set COLLECT_EVERY_MINUTES instead, and the app runs these jobs itself."""

from fastapi import APIRouter, Depends

from .deps import App, officer_only

router = APIRouter(prefix="/jobs", dependencies=[Depends(officer_only)])


@router.post("/collect")
def collect(app: App) -> dict:
    """Run every 15 minutes: save the latest gauge readings and official warnings, and work out the outlook."""
    return app.collector.collect()


@router.post("/backfill")
def backfill(app: App) -> dict:
    """Run once: load the last month of readings."""
    return app.collector.backfill()
