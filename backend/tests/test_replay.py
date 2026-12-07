"""The Cyclone Ditwah replay saved in app/data, and the counts taken from it."""

from app.clock import HOUR
from app.models import Gauge
from app.services.replay import END, START, _facts, _reached, ditwah


def test_the_saved_replay_covers_the_cyclone():
    replay = ditwah()
    assert len(replay.gauges) == len(replay.history) == len(replay.reached) > 30
    assert all(START - 3 * HOUR <= time < END for history in replay.history for time, _, _ in history.points)


def test_hanwella_was_at_alert_19_hours_before_major_flood():
    alert, minor, major = ditwah().reached["hanwella"]
    assert alert < minor < major
    assert round((major - alert) / HOUR) == 19


def test_the_facts_are_counted_from_the_readings():
    gauge = Gauge(id="g", name="G", basin="R", lat=7, lon=80, steps=[2, 3, 4])
    every_hour = range(START, END, HOUR)
    readings = {
        "flooded": [(time, min(5, i)) for i, time in enumerate(every_hour)],  # 2 at hour 2, up to 4 at hour 4
        "silent": [(START, 1.0)],
        "already high": [(time, 5 if i > 90 else 2) for i, time in enumerate(every_hour)],
    }
    reached = {name: _reached(points, gauge) for name, points in readings.items()}
    assert reached["silent"] == [None, None, None]
    assert [str(fact) for fact in _facts(readings, reached)] == [
        "2 of 3 river gauges reached Major flood level.",
        "A typical river took 2 hours to rise from Alert to Major flood.",
        "1 gauges stopped reporting for a day or more.",
    ]
