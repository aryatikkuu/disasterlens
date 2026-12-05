"""Keeps the river data up to date: every 15 minutes, plus a one-time month of history."""

import httpx

from ..models import Gauge
from ..sources.gauges import IrrigationGauges
from ..sources.geocode import Nominatim
from ..sources.history import OpenHistory
from ..store import Collection
from .readings import ReadingLog


class Collector:
    """Copies readings from the public sources into our own reading log."""

    def __init__(
        self,
        live: IrrigationGauges,
        history: OpenHistory,
        geocoder: Nominatim,
        gauges: Collection[Gauge],
        log: ReadingLog,
    ):
        self._live = live
        self._history = history
        self._geocoder = geocoder
        self._gauges = gauges
        self._log = log

    def collect(self, days: float = 1) -> dict:
        """Save the latest station details and readings. Safe to run as often as needed."""
        gauges, readings = self._live.fetch(days)
        for gauge in gauges:
            gauge.district = self._district_of(gauge)
            self._gauges.put(gauge)
        return {"gauges": len(gauges), "new_readings": self._log.add(readings)}

    def backfill(self) -> dict:
        """Load the last month at once: 7 days from the official service, the rest from
        the open history. Readings already saved are skipped, so it can be run again."""
        result = self.collect(days=7)
        result["new_readings"] += self._log.add(self._history.fetch())
        return result

    def _district_of(self, gauge: Gauge) -> str | None:
        """Look the district up once per station, then reuse the saved one."""
        saved = self._gauges.get(gauge.id)
        if saved and saved.district:
            return saved.district
        try:
            return self._geocoder.name_of(round(gauge.lat, 3), round(gauge.lon, 3)).district
        except httpx.HTTPError:
            return None  # tried again on the next run
