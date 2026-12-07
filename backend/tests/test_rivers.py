"""River status and history come from stored readings through the flood rules."""

import pytest

from app.clock import HOUR, now
from app.hazards import FLOOD
from app.models import Gauge, GaugeHistory, Reading, ReadingDay
from app.services.places import _reasons
from app.services.readings import ReadingLog
from app.services.rivers import RiverService
from app.store import Collection
from app.store.sqlite import SqliteStore


@pytest.fixture
def rivers(tmp_path):
    store = SqliteStore(str(tmp_path / "test.db"))
    gauges = Collection(store, "gauges", Gauge)
    log = ReadingLog(Collection(store, "readings", ReadingDay))
    gauges.put(Gauge(id="g", name="G", basin="Kelani Ganga", lat=6.9, lon=80.0, steps=[5, 6, 7]))
    start = now() - 4 * HOUR
    log.add(Reading(gauge_id="g", time=start + hour * HOUR, level=4.0 + hour * 0.5) for hour in range(4))
    return RiverService(gauges, log, FLOOD), log, start


def test_current_status_and_rise(rivers):
    service, _, _ = rivers
    [status] = service.current()
    assert status.level == 5.5
    assert status.severity.key == "alert"
    assert status.rise_per_hour == 0.5


def test_adding_the_same_readings_twice_saves_nothing_new(rivers):
    _, log, start = rivers
    assert log.add([Reading(gauge_id="g", time=start, level=4.0)]) == 0


def test_history_keeps_the_peak_of_each_window(rivers):
    service, _, _ = rivers
    [history] = service.history(days=1, step_hours=24)
    assert isinstance(history, GaugeHistory)
    assert max(level for _, level, _ in history.points) == 5.5


def test_a_lone_faulty_reading_is_not_a_flood(rivers):
    service, log, start = rivers
    log.add([Reading(gauge_id="g", time=start + 30 * 60, level=11.25)])  # between 4.0 and 4.5
    [history] = service.history(days=1, step_hours=1)
    assert max(level for _, level, _ in history.points) == 5.5


def test_a_place_names_its_nearest_gauge_and_how_far_it_is(rivers):
    service, _, _ = rivers
    near = service.near(6.9, 80.2)  # about 22 km east of the gauge
    [reason] = _reasons(near, [], None, [], 0)
    assert str(reason) == "The river gauge G on the Kelani Ganga (22 km away) is at Alert level and rising."


@pytest.fixture
def silent_rivers(tmp_path):
    """Gauges named after the hours since they last reported, always at a normal level, each 11 km
    further east. The last one is too far away to count as near."""
    store = SqliteStore(str(tmp_path / "test.db"))
    gauges = Collection(store, "gauges", Gauge)
    log = ReadingLog(Collection(store, "readings", ReadingDay))
    for km, hours in {0: 10, 11: 60, 22: 1, 33: 2, 110: 200}.items():
        gauges.put(Gauge(id=f"{hours}h", name=f"{hours}h", basin="R", lat=7, lon=80 + km / 110.5, steps=[5, 6, 7]))
        log.add([Reading(gauge_id=f"{hours}h", time=now() - hours * HOUR, level=1)])
    return RiverService(gauges, log, FLOOD)


def test_an_old_reading_is_not_taken_as_the_river_now(silent_rivers):
    found = {s.gauge.id: (s.severity.key, s.fresh) for s in silent_rivers.current()}
    assert found == {
        "1h": ("normal", True), "2h": ("normal", True), "10h": ("normal", False), "60h": ("unknown", False),
    }


def test_a_silent_gauge_is_never_swapped_for_one_further_away(silent_rivers):
    def names(lon: float) -> list[str]:
        return [status.gauge.id for status, _ in silent_rivers.near(7, lon)]

    assert names(80.0) == ["10h", "60h", "1h"]  # up to the first that still reports
    assert names(80.3) == ["2h"]
