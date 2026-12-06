"""River status and history come from stored readings through the flood rules."""

import pytest

from app.hazards import FLOOD
from app.models import Gauge, GaugeHistory, Reading, ReadingDay, now
from app.services.readings import ReadingLog
from app.services.places import _reasons
from app.services.rivers import RiverService
from app.store import Collection
from app.store.sqlite import SqliteStore

HOUR = 3600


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


def test_nearest_gauge(rivers):
    service, _, _ = rivers
    status, distance = service.nearest(6.9, 80.0)
    assert status.gauge.id == "g" and distance == 0


def test_a_place_names_its_nearest_gauge_and_how_far_it_is(rivers):
    service, _, _ = rivers
    nearest = service.nearest(6.9, 80.2)  # about 22 km east of the gauge
    [reason] = _reasons(nearest, [], None, [], 0)
    assert str(reason) == "The nearest river gauge, G on the Kelani Ganga (22 km away), is at Alert level and rising."
