"""Keeps our own copy of the public data up to date: river readings and Met warnings every
15 minutes, plus a one-time month of river history."""

import httpx

from ..models import Gauge
from ..sources.gauges import IrrigationGauges
from ..sources.geocode import Nominatim
from ..sources.history import OpenHistory
from ..store import Collection
from .met_archive import MetArchive
from .readings import ReadingLog


class Collector:
    """Copies readings and warnings from the public sources into our own store."""

    def __init__(
        self,
        live: IrrigationGauges,
        history: OpenHistory,
        geocoder: Nominatim,
        gauges: Collection[Gauge],
        log: ReadingLog,
        met: MetArchive,
    ):
        self._live = live
        self._history = history
        self._geocoder = geocoder
        self._gauges = gauges
        self._log = log
        self._met = met

    def collect(self, days: float = 1) -> dict:
        """Save the latest station details, readings and Met warnings. Safe to run as often as needed."""
        gauges, readings = self._live.fetch(days)
        for gauge in gauges:
            gauge.district = self._district_of(gauge)
            self._gauges.put(gauge)
        return {"gauges": len(gauges), "new_readings": self._log.add(readings), "met_warnings": self._save_met()}

    def backfill(self) -> dict:
        """Load the last month at once: 7 days from the official service, the rest from
        the open history. Readings already saved are skipped, so it can be run again."""
        result = self.collect(days=7)
        result["new_readings"] += self._log.add(self._history.fetch())
        return result

    def _save_met(self) -> int | str:
        """How many Met warnings were saved. A busy Met feed must not stop the river readings."""
        try:
            return self._met.save()
        except (httpx.HTTPError, ValueError) as error:
            return f"not saved this time: {error}"  # tried again on the next run

    def _district_of(self, gauge: Gauge) -> str | None:
        """Look the district up once per station, then reuse the saved one."""
        saved = self._gauges.get(gauge.id)
        if saved and saved.district:
            return saved.district
        try:
            return self._geocoder.name_of(round(gauge.lat, 3), round(gauge.lon, 3)).district
        except httpx.HTTPError:
            return None  # tried again on the next run
