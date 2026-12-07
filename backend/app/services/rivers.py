"""River gauges as citizens and officers see them: now, over the past month, and nearby."""

from ..cache import cached
from ..clock import DAY, HOUR, now
from ..geo import km_between
from ..hazards import UNKNOWN, HazardProfile
from ..models import Gauge, GaugeHistory, GaugeStatus
from ..store import Collection
from .readings import ReadingLog

TREND_WINDOW = 3 * HOUR  # the rise per hour is measured over the last 3 hours
NEAR_KM = 40  # a normal level at a gauge further away than this does not make a place safe

# Gauges report hourly, but can go silent in a flood (13 of 39 did, for a day or more, in Cyclone Ditwah). By a reading's age:
FRESH = 6 * HOUR  # up to here it shows the river now; after it, only a high level still counts
KNOWN = 48 * HOUR  # after this the river's level is not known
LISTED = 7 * DAY  # after this the gauge is left out


class RiverService:
    """Applies the hazard rules to the stored readings. All numbers come from real data."""

    def __init__(self, gauges: Collection[Gauge], log: ReadingLog, hazard: HazardProfile):
        self._gauges = gauges
        self._log = log
        self._hazard = hazard

    @cached(seconds=5 * 60)
    def current(self) -> list[GaugeStatus]:
        """The latest reading of every gauge that reported in the last week, and whether it still counts."""
        series = self._log.series(since=now() - LISTED)
        statuses = []
        for gauge in self._gauges.find():
            points = without_spikes(series.get(gauge.id, []))
            if not points:
                continue
            time, level = points[-1]
            age = now() - time
            statuses.append(GaugeStatus(
                gauge=gauge,
                time=time,
                level=level,
                severity=self._hazard.assess(level, gauge.steps) if age <= KNOWN else UNKNOWN,
                rise_per_hour=rise_per_hour(points),
                fresh=age <= FRESH,
            ))
        return statuses

    @cached(seconds=5 * 60)
    def history(self, days: int = 30, step_hours: int = 3) -> list[GaugeHistory]:
        """Each gauge over the last `days`, one point every few hours."""
        gauges = {gauge.id: gauge for gauge in self._gauges.find()}
        series = self._log.series(since=now() - days * DAY)
        return [
            summary(gauges[gauge_id], without_spikes(points), self._hazard, step_hours)
            for gauge_id, points in series.items() if gauge_id in gauges
        ]

    def near(self, lat: float, lon: float) -> list[tuple[GaugeStatus, float]]:
        """The closest gauge to a point and how far away it is in km. If that gauge has gone silent,
        the next ones nearby too, up to the first that still reports."""
        options = [(status, km_between(lat, lon, status.gauge.lat, status.gauge.lon)) for status in self.current()]
        found: list[tuple[GaugeStatus, float]] = []
        for status, km in sorted(options, key=lambda option: option[1]):
            if found and (found[-1][0].fresh or km > NEAR_KM):
                break
            found.append((status, km))
        return found


def summary(gauge: Gauge, points: list[tuple[int, float]], hazard: HazardProfile, step_hours: int = 3) -> GaugeHistory:
    """A gauge's highest level in every few-hour window, with its warning level.

    The highest, not the average, so a short flood peak is never hidden.
    """
    peaks: dict[int, float] = {}
    for time, level in points:
        start = time - time % (step_hours * HOUR)
        peaks[start] = max(level, peaks.get(start, level))
    return GaugeHistory(gauge_id=gauge.id, points=[
        (start, level, hazard.assess(level, gauge.steps).rank) for start, level in sorted(peaks.items())
    ])


def without_spikes(points: list[tuple[int, float]]) -> list[tuple[int, float]]:
    """Replace each level with the middle of itself and its two neighbours.

    The real data has single faulty readings (e.g. 1.27 -> 11.25 -> 1.25 in one hour) that would
    show as floods. A lone spike is removed; a real rise, seen in two readings in a row, stays.
    The newest reading has no later neighbour, so it is kept as it is: a real rise is never delayed.
    """
    levels = [level for _, level in points]
    middles = [sorted(levels[i - 1:i + 2])[1] for i in range(1, len(levels) - 1)]
    smoothed = levels[:1] + middles + levels[1:][-1:]
    return list(zip([time for time, _ in points], smoothed))


def rise_per_hour(points: list[tuple[int, float]]) -> float | None:
    """How fast the level changed over the last few hours (negative when falling)."""
    last_time, last_level = points[-1]
    earlier = [(time, level) for time, level in points if last_time - TREND_WINDOW <= time < last_time]
    if not earlier:
        return None
    first_time, first_level = earlier[0]
    return round((last_level - first_level) / ((last_time - first_time) / HOUR), 3)
