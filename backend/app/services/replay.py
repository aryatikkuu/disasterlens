"""Cyclone Ditwah (November 2025) from the real river readings, to watch on the map and to show how
much warning the rivers gave. Built once and saved in app/data."""

from collections import defaultdict
from datetime import datetime
from functools import cache
from pathlib import Path
from statistics import median

from ..hazards import FLOOD
from ..models import SRI_LANKA_TIME, Gauge, Phrase, Replay, phrase
from ..sources.gauges import IrrigationGauges
from ..sources.history import SINCE_NOVEMBER_2025, OpenHistory
from .rivers import HOUR, summary, without_spikes

FILE = Path(__file__).parent.parent / "data" / "ditwah.json"
START = int(datetime(2025, 11, 25, tzinfo=SRI_LANKA_TIME).timestamp())
END = int(datetime(2025, 12, 4, tzinfo=SRI_LANKA_TIME).timestamp())
SILENT = 24 * HOUR  # some gauges skip every night, so only a full day without readings counts as silent


@cache
def ditwah() -> Replay:
    return Replay.model_validate_json(FILE.read_text(encoding="utf-8"))


def build_file() -> dict:
    """Download the readings of every gauge that has warning levels, and save the replay.
    Run with: python -m app.cli ditwah"""
    series: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for reading in OpenHistory().fetch(SINCE_NOVEMBER_2025):
        if START <= reading.time < END:
            series[reading.gauge_id].append((reading.time, reading.level))
    gauges = [gauge for gauge in IrrigationGauges().fetch()[0] if gauge.steps and gauge.id in series]
    readings = {gauge.id: without_spikes(sorted(series[gauge.id])) for gauge in gauges}

    reached = {gauge.id: _reached(readings[gauge.id], gauge) for gauge in gauges}
    replay = Replay(
        gauges=gauges,
        history=[summary(gauge, readings[gauge.id], FLOOD) for gauge in gauges],
        reached=reached,
        facts=_facts(readings, reached),
    )
    FILE.write_text(replay.model_dump_json(), encoding="utf-8")
    return {"gauges": len(gauges), "bytes": FILE.stat().st_size, "facts": [str(fact) for fact in replay.facts]}


def _reached(points: list[tuple[int, float]], gauge: Gauge) -> list[int | None]:
    """When the river first reached each of the gauge's warning levels, or None if it never did."""
    return [next((time for time, level in points if level >= step), None) for step in gauge.steps]


def _facts(readings: dict[str, list[tuple[int, float]]], reached: dict[str, list[int | None]]) -> list[Phrase]:
    """What happened, counted from the readings."""
    flooded = {gauge_id: times for gauge_id, times in reached.items() if times[-1]}
    hours = [  # gauges already high when the replay starts say nothing about how fast the river rose
        (major - alert) / HOUR
        for gauge_id, (alert, _, major) in flooded.items() if alert > readings[gauge_id][0][0]
    ]
    silent = [gauge_id for gauge_id, points in readings.items() if _longest_gap(points) >= SILENT]
    return [
        phrase("{flooded} of {all} river gauges reached Major flood level.", flooded=len(flooded), all=len(readings)),
        phrase("A typical river took {hours} hours to rise from Alert to Major flood.", hours=round(median(hours))),
        phrase("{silent} gauges stopped reporting for a day or more.", silent=len(silent)),
    ]


def _longest_gap(points: list[tuple[int, float]]) -> int:
    times = [START, *(time for time, _ in points), END]
    return max(later - earlier for earlier, later in zip(times, times[1:]))
