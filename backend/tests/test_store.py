"""Every store must behave like Firestore for the three calls the app uses.

The Postgres store is tested too when TEST_DATABASE_URL names an empty test database."""

import os
import uuid

import pytest

from app.models import Gauge
from app.store import Collection, DocumentStore
from app.store.sqlite import SqliteStore

POSTGRES = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture(params=["sqlite", "postgres"])
def store(request, tmp_path) -> DocumentStore:
    if request.param == "sqlite":
        return SqliteStore(str(tmp_path / "test.db"))
    if not POSTGRES:
        pytest.skip("set TEST_DATABASE_URL to test the Postgres store")
    from app.store.postgres import PostgresStore

    return PostgresStore(POSTGRES)


def test_put_get_and_find(store):
    things = f"things-{uuid.uuid4().hex}"  # a fresh collection, so runs never see each other's data
    store.put(things, "a", {"id": "a", "day": "2026-12-01", "until": 100})
    store.put(things, "b", {"id": "b", "day": "2026-12-05", "until": 300})
    store.put(things, "b", {"id": "b", "day": "2026-12-05", "until": 200})  # replaces the first b

    assert store.get(things, "a") == {"id": "a", "day": "2026-12-01", "until": 100}
    assert store.get(things, "missing") is None
    assert [doc["id"] for doc in store.find(things, "day", "2026-12-03")] == ["b"]
    assert [doc["until"] for doc in store.find(things, "until", 150)] == [200]  # numbers compare as numbers
    assert len(store.find(things)) == 2


def test_collection_round_trips_models(store):
    gauges = Collection(store, f"gauges-{uuid.uuid4().hex}", Gauge)
    gauge = Gauge(id="hanwella", name="Hanwella", basin="Kelani Ganga", lat=6.9, lon=80.08)

    gauges.put(gauge)

    assert gauges.get("hanwella") == gauge
