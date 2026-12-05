"""The local store must behave like Firestore for the three calls the app uses."""

from app.models import Gauge
from app.store import Collection
from app.store.sqlite import SqliteStore


def test_put_get_and_find(tmp_path):
    store = SqliteStore(str(tmp_path / "test.db"))
    store.put("things", "a", {"id": "a", "day": "2026-12-01"})
    store.put("things", "b", {"id": "b", "day": "2026-12-05"})

    assert store.get("things", "a") == {"id": "a", "day": "2026-12-01"}
    assert store.get("things", "missing") is None
    assert [doc["id"] for doc in store.find("things", "day", "2026-12-03")] == ["b"]
    assert len(store.find("things")) == 2


def test_collection_round_trips_models(tmp_path):
    gauges = Collection(SqliteStore(str(tmp_path / "test.db")), "gauges", Gauge)
    gauge = Gauge(id="hanwella", name="Hanwella", basin="Kelani Ganga", lat=6.9, lon=80.08)

    gauges.put(gauge)

    assert gauges.get("hanwella") == gauge
