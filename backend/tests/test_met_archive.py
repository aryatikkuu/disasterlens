"""Saving Met warnings, as the Department's feed keeps no history."""

import httpx

from app.clock import DAY, now
from app.models import MetWarning, SavedMetWarning
from app.services.met_archive import MetArchive
from app.store import Collection
from app.store.sqlite import SqliteStore


def warning(warning_id: str, ended_days_ago: float) -> MetWarning:
    until = int(now() - ended_days_ago * DAY)  # negative: still in force
    return MetWarning(
        id=warning_id, event="Heavy Rain", level="amber", rank=2, label="Amber Warning (Be Prepared)",
        colour="#ff8f00", headline={"en": "h", "si": "h", "ta": "h"}, description={"en": "d", "si": "d", "ta": "d"},
        starts=until - DAY, until=until, districts=["Ampara"], divisions=[], unplaced=[],
        geometry={"type": "MultiPolygon", "coordinates": [[[[81, 7], [82, 7], [82, 8], [81, 7]]]]},
    )


class FakeFeed:
    """Stands in for the Department's feed: whatever is in force right now."""

    def __init__(self):
        self.in_force: list[MetWarning] = []
        self.busy = False

    def current(self) -> list[MetWarning]:
        if self.busy:
            raise httpx.ConnectError("429 Too Many Requests")
        return self.in_force


def archive_of(feed: FakeFeed, tmp_path) -> MetArchive:
    return MetArchive(feed, Collection(SqliteStore(str(tmp_path / "t.db")), "met_warnings", SavedMetWarning))


def test_saved_warnings_come_back_whole_until_they_are_too_old(tmp_path):
    feed = FakeFeed()
    archive = archive_of(feed, tmp_path)
    feed.in_force = [warning("last-week", ended_days_ago=7), warning("long-ago", ended_days_ago=40)]
    assert archive.save() == 2

    feed.in_force = []  # gone from the feed, but still in our history
    [kept] = archive.history(days=30)
    assert kept.id == "last-week"
    assert kept.geometry["coordinates"][0][0][1] == [82, 7]  # the outline survives being saved as text


def test_while_the_feed_is_busy_the_saved_warnings_still_in_force_stand_in(tmp_path):
    feed = FakeFeed()
    archive = archive_of(feed, tmp_path)
    feed.in_force = [warning("today", ended_days_ago=-0.5), warning("yesterday", ended_days_ago=0.5)]
    archive.save()

    feed.busy = True
    assert [kept.id for kept in archive.in_force()] == ["today"]


def test_it_knows_when_the_feed_has_not_answered(tmp_path):
    feed = FakeFeed()
    archive = archive_of(feed, tmp_path)
    feed.busy = True
    assert archive.in_force() == [] and not archive.up_to_date()  # no warnings seen, but not checked either

    feed.busy = False
    assert archive.in_force() == [] and archive.up_to_date()  # really none
