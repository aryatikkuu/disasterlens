"""River gauges as citizens and officers see them: now, over the past month, and nearby."""

from ..cache import cached
from ..geo import km_between
from ..hazards import HazardProfile
from ..models import Gauge, GaugeHistory, GaugeStatus, now
from ..store import Collection
from .readings import ReadingLog

HOUR = 3600
TREND_WINDOW = 3 * HOUR  # the rise per hour is measured over the last 3 hours


class RiverService:
    """Applies the hazard rules to the stored readings. All numbers come from real data."""

    def __init__(self, gauges: Collection[Gauge], log: ReadingLog, hazard: HazardProfile):
        self._gauges = gauges
        self._log = log
        self._hazard = hazard

    @cached(seconds=5 * 60)
    def current(self) -> list[GaugeStatus]:
        """The latest reading of every gauge that reported in the last two days."""
        series = self._log.series(since=now() - 48 * HOUR)
        statuses = []
        for gauge in self._gauges.find():
            points = _without_spikes(series.get(gauge.id, []))
            if not points:
                continue
            time, level = points[-1]
            statuses.append(GaugeStatus(
                gauge=gauge,
                time=time,
                level=level,
                severity=self._hazard.assess(level, gauge.steps),
                rise_per_hour=_rise_per_hour(points),
            ))
        return statuses

    @cached(seconds=5 * 60)
    def history(self, days: int = 30, step_hours: int = 3) -> list[GaugeHistory]:
        """Each gauge's highest level in every few-hour window, with its warning level.

        The highest, not the average, so a short flood peak is never hidden.
        """
        steps = {gauge.id: gauge.steps for gauge in self._gauges.find()}
        window = step_hours * HOUR
        histories = []
        for gauge_id, points in self._log.series(since=now() - days * 24 * HOUR).items():
            peaks: dict[int, float] = {}
            for time, level in _without_spikes(points):
                start = time - time % window
                peaks[start] = max(level, peaks.get(start, level))
            histories.append(GaugeHistory(gauge_id=gauge_id, points=[
                (start, level, self._hazard.assess(level, steps.get(gauge_id)).rank)
                for start, level in sorted(peaks.items())
            ]))
        return histories

    def nearest(self, lat: float, lon: float) -> tuple[GaugeStatus, float] | None:
        """The closest reporting gauge to a point, and how far away it is in km."""
        options = [(status, km_between(lat, lon, status.gauge.lat, status.gauge.lon)) for status in self.current()]
        return min(options, key=lambda option: option[1], default=None)


def _without_spikes(points: list[tuple[int, float]]) -> list[tuple[int, float]]:
    """Replace each level with the middle of itself and its two neighbours.

    The real data has single faulty readings (e.g. 1.27 -> 11.25 -> 1.25 in one hour) that would
    show as floods. A lone spike is removed; a real rise, seen in two readings in a row, stays.
    The newest reading has no later neighbour, so it is kept as it is: a real rise is never delayed.
    """
    levels = [level for _, level in points]
    middles = [sorted(levels[i - 1:i + 2])[1] for i in range(1, len(levels) - 1)]
    smoothed = levels[:1] + middles + levels[1:][-1:]
    return list(zip([time for time, _ in points], smoothed))


def _rise_per_hour(points: list[tuple[int, float]]) -> float | None:
    """How fast the level changed over the last few hours (negative when falling)."""
    last_time, last_level = points[-1]
    earlier = [(time, level) for time, level in points if last_time - TREND_WINDOW <= time < last_time]
    if not earlier:
        return None
    first_time, first_level = earlier[0]
    return round((last_level - first_level) / ((last_time - first_time) / HOUR), 3)
