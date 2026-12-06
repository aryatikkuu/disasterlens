"""The in-app timer fills the gap after a sleep, then collects every few minutes."""

import pytest

from app.services import data_timer
from app.services.data_timer import DataTimer


class FakeCollector:
    def __init__(self):
        self.runs = []

    def backfill(self) -> dict:
        self.runs.append("backfill")
        raise RuntimeError("a busy source")  # must not stop the timer

    def collect(self) -> dict:
        self.runs.append("collect")
        return {"gauges": 40}


class Stop(Exception):
    pass


def test_backfill_first_then_collect_every_15_minutes_even_after_a_failure(monkeypatch):
    collector, waits = FakeCollector(), []

    def sleep(seconds: float) -> None:
        if len(waits) == 2:
            raise Stop  # end the endless loop after two rounds
        waits.append(seconds)

    monkeypatch.setattr(data_timer.time, "sleep", sleep)
    with pytest.raises(Stop):
        DataTimer(collector, every_minutes=15)._run()
    assert collector.runs == ["backfill", "collect", "collect"]
    assert waits == [15 * 60, 15 * 60]
