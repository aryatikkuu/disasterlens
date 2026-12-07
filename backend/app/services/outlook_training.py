"""Teaches the outlook from the past: the river readings since November 2025, and the rain forecast as it was
given each time. Also tests how often it would have been right.

Run with: python -m app.cli outlook
"""

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterator
from datetime import date, datetime, timezone
from statistics import mean, median
from typing import NamedTuple

from ..clock import DAY, HOUR
from ..models import Gauge, Phrase, phrase
from ..sources.gauges import IrrigationGauges
from ..sources.history import SINCE_NOVEMBER_2025, OpenHistory
from ..sources.past_rain import PastForecasts
from .outlook import FILE, LIKELY, LOW, POSSIBLE, Lessons, in_words, river_rain, signs
from .rivers import FRESH, rise_per_hour, without_spikes

STEP = 3 * HOUR  # how often the past is looked at
RECENT = 12  # readings, more than enough to see how fast the river rises
ENOUGH = 4  # readings in a day, or we can't tell whether the river reached Alert

Series = dict[str, list[tuple[int, float]]]  # gauge id -> (time, level), oldest first


class Moment(NamedTuple):
    """A river below Alert level at some time in the past."""

    gauge_id: str
    time: int
    signs: list[float]
    rose: bool  # it reached Alert in the next 24 hours


def build_file() -> dict:
    """Learn from every moment in the past, and save what was learnt and how well it did."""
    from sklearn.linear_model import LogisticRegression  # in requirements-dev.txt, as the app itself doesn't need it
    from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict

    series = OpenHistory().series(SINCE_NOVEMBER_2025)
    usual = {gauge_id: median(level for _, level in points) for gauge_id, points in series.items()}
    gauges = [g for g in IrrigationGauges().fetch()[0] if g.steps and g.id in usual and usual[g.id] < g.steps[0]]
    moments = list(_moments(gauges, series, usual))
    known, rose = [moment.signs for moment in moments], [moment.rose for moment in moments]

    # The test: two months at a time, after learning only from the other months. It never saw what it is tested on.
    model = LogisticRegression()
    chances = cross_val_predict(
        model, known, rose, groups=[_two_months(m.time) for m in moments], cv=LeaveOneGroupOut(), method="predict_proba"
    )[:, 1]
    tested, report = _test(gauges, series, moments, list(chances))

    model.fit(known, rose)
    FILE.write_text(Lessons(
        usual={gauge.id: usual[gauge.id] for gauge in gauges},
        base=model.intercept_[0], weights=list(model.coef_[0]), tested=tested,
    ).model_dump_json(indent=1), encoding="utf-8")
    return {"moments": len(moments), **report, "tested": [str(fact) for fact in tested]}


def _moments(gauges: list[Gauge], series: Series, usual: dict[str, float]) -> Iterator[Moment]:
    """Every gauge every 3 hours, as the app would have seen it then, and what the river did next."""
    start = min(points[0][0] for points in series.values()) // DAY * DAY + DAY
    end = max(points[-1][0] for points in series.values()) - DAY
    days = [datetime.fromtimestamp(time, timezone.utc).date() for time in (start, end + 2 * DAY)]
    forecasts = {gauge.id: PastForecasts().next_day_mm(gauge.lat, gauge.lon, *days) for gauge in gauges}
    times = {gauge.id: [time for time, _ in series[gauge.id]] for gauge in gauges}
    smooth = {gauge.id: without_spikes(series[gauge.id]) for gauge in gauges}

    for time in range(start, end, STEP):
        rain = {gauge.id: forecasts[gauge.id][time] for gauge in gauges}
        over_river = river_rain(gauges, rain)
        for gauge in gauges:
            seen, next_day = (bisect_right(times[gauge.id], moment) for moment in (time, time + DAY))
            before = without_spikes(series[gauge.id][max(0, seen - RECENT):seen])
            after = [level for _, level in smooth[gauge.id][seen:next_day]]
            alert = gauge.steps[0]
            if not before or time - before[-1][0] > FRESH or before[-1][1] >= alert or len(after) < ENOUGH:
                continue
            yield Moment(gauge.id, time, signs(
                alert, usual[gauge.id], before[-1][1], rise_per_hour(before), rain[gauge.id], over_river[gauge.basin]
            ), max(after) >= alert)


def _test(
    gauges: list[Gauge], series: Series, moments: list[Moment], chances: list[float]
) -> tuple[list[Phrase], dict]:
    """How many of the past rises it would have seen coming, how early, and how often each word was right."""
    said = defaultdict(list)  # gauge id -> (time, chance)
    right = defaultdict(list)  # "possible" -> whether the river rose, each time it said so
    for moment, chance in zip(moments, chances):
        said[moment.gauge_id].append((moment.time, chance))
        right[in_words(chance).key].append(moment.rose)

    hours = {}  # (gauge id, time of the rise) -> how early it was seen coming, or None if it was missed
    for gauge in gauges:
        for rise in _rises(without_spikes(series[gauge.id]), gauge.steps[0]):
            day_before = [(time, chance) for time, chance in said[gauge.id] if rise - DAY <= time < rise]
            if day_before:  # else the gauge was silent, so nothing could be said
                warned = [time for time, chance in day_before if in_words(chance) != LOW]
                hours[gauge.id, rise] = (rise - warned[0]) / HOUR if warned else None

    caught = [early for early in hours.values() if early is not None]
    ditwah = [early for (_, rise), early in hours.items() if _day(rise).year == 2025]
    tested = [
        phrase(
            "Tested on a year of past readings, it saw {caught} of {rises} rises to Alert level coming, "
            "usually about {hours} hours before.",
            caught=len(caught), rises=len(hours), hours=round(median(caught)),
        ),
        phrase(
            "When it said Possible, the river rose {possible} times out of 100. When it said Likely, {likely} times.",
            possible=round(100 * mean(right[POSSIBLE.key])), likely=round(100 * mean(right[LIKELY.key])),
        ),
    ]
    return tested, {"rises in late 2025": len(ditwah), "seen coming": sum(early is not None for early in ditwah)}


def _rises(points: list[tuple[int, float]], alert: float) -> Iterator[int]:
    """Each time the river reached Alert level after a day or more below it."""
    last_high = None
    for time, level in points:
        if level >= alert:
            if last_high is None or time - last_high > DAY:
                yield time
            last_high = time


def _two_months(time: int) -> int:
    """Which pair of months a time is in. November and December go together, so all of Cyclone Ditwah does."""
    return (_day(time).year * 12 + _day(time).month - 1) // 2


def _day(time: int) -> date:
    return datetime.fromtimestamp(time, timezone.utc).date()
