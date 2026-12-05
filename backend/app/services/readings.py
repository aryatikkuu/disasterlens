"""The reading log: every gauge reading we have, kept for the time slider and charts."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import datetime, timezone

from ..models import Reading, ReadingDay
from ..store import Collection


class ReadingLog:
    """Stores readings as one document per gauge per day, and reads them back as series.

    A month for 40 gauges is about 1,200 small documents, cheap to read in one go.
    """

    def __init__(self, days: Collection[ReadingDay]):
        self._days = days

    def add(self, readings: Iterable[Reading]) -> int:
        """Merge readings into their day documents. Returns how many were new."""
        batches: dict[str, list[Reading]] = defaultdict(list)
        for reading in readings:
            batches[f"{reading.gauge_id}_{_day(reading.time)}"].append(reading)

        added = 0
        for doc_id, batch in batches.items():
            first = batch[0]
            doc = self._days.get(doc_id) or ReadingDay(
                id=doc_id, gauge_id=first.gauge_id, day=_day(first.time)
            )
            before = len(doc.points)
            doc.points.update({str(reading.time): reading.level for reading in batch})
            if len(doc.points) > before:
                added += len(doc.points) - before
                self._days.put(doc)
        return added

    def series(self, since: int) -> dict[str, list[tuple[int, float]]]:
        """Every gauge's readings from `since` onwards, oldest first."""
        series: dict[str, list[tuple[int, float]]] = defaultdict(list)
        for doc in self._days.find("day", _day(since)):
            series[doc.gauge_id] += [
                (int(time), level) for time, level in doc.points.items() if int(time) >= since
            ]
        return {gauge_id: sorted(points) for gauge_id, points in series.items()}


def _day(time: int) -> str:
    return datetime.fromtimestamp(time, timezone.utc).strftime("%Y-%m-%d")
