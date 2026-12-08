"""Keeps our own copy of the public data up to date: river readings, official warnings and the outlook for the
rivers every 15 minutes, plus a one-time month of river history."""

from collections.abc import Callable

import httpx

from ..models import Gauge
from ..sources.gauges import IrrigationGauges
from ..sources.geocode import Geocoder
from ..sources.history import OpenHistory
from ..store import Collection
from .met_archive import MetArchive
from .official import OfficialWarnings
from .outlook import OutlookService
from .readings import ReadingLog


class Collector:
    """Copies readings and warnings from the public sources into our own store."""

    def __init__(
        self,
        live: IrrigationGauges,
        history: OpenHistory,
        geocoder: Geocoder,
        gauges: Collection[Gauge],
        log: ReadingLog,
        met: MetArchive,
        official: OfficialWarnings,
        outlook: OutlookService,
    ):
        self._live = live
        self._history = history
        self._geocoder = geocoder
        self._gauges = gauges
        self._log = log
        self._met = met
        self._official = official
        self._outlook = outlook

    def collect(self, days: float = 1) -> dict:
        """Save the latest station details, readings, official warnings and outlook. Safe to run as often as needed."""
        gauges, readings = self._live.fetch(days)
        for gauge in gauges:
            gauge.district = self._geocoder.name_of(gauge.lat, gauge.lon).district
            self._gauges.put(gauge)
        return {
            "gauges": len(gauges),
            "new_readings": self._log.add(readings),
            "met_warnings": _saved(self._met.save),
            "official_warnings": _saved(self._official.save),
            "outlook": _saved(self._outlook.save),
        }

    def backfill(self) -> dict:
        """Load the last month at once: 7 days from the official service, the rest from
        the open history. Readings already saved are skipped, so it can be run again."""
        result = self.collect(days=7)
        result["new_readings"] += self._log.add(self._history.fetch())
        return result


def _saved(save: Callable[[], int]) -> int | str:
    """How many were saved. A busy source must not stop the river readings."""
    try:
        return save()
    except (httpx.HTTPError, ValueError) as error:
        return f"not saved this time: {error}"  # tried again on the next run
