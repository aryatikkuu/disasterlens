"""Saving Met warnings, as the Department's feed keeps no history."""

from app.models import MetWarning, SavedMetWarning, now
from app.services.met_archive import DAY, MetArchive
from app.store import Collection
from app.store.sqlite import SqliteStore


def warning(warning_id: str, ended_days_ago: float) -> MetWarning:
    until = int(now() - ended_days_ago * DAY)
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

    def current(self) -> list[MetWarning]:
        return self.in_force


def test_saved_warnings_come_back_whole_until_they_are_too_old(tmp_path):
    feed = FakeFeed()
    archive = MetArchive(feed, Collection(SqliteStore(str(tmp_path / "t.db")), "met_warnings", SavedMetWarning))
    feed.in_force = [warning("last-week", ended_days_ago=7), warning("long-ago", ended_days_ago=40)]
    assert archive.save() == 2

    feed.in_force = []  # gone from the feed, but still in our history
    [kept] = archive.history(days=30)
    assert kept.id == "last-week"
    assert kept.geometry["coordinates"][0][0][1] == [82, 7]  # the outline survives being saved as text
