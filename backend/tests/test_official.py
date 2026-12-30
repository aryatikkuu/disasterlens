"""The official warnings on the DMC's site, saved and found again."""

import re
from datetime import datetime
from types import SimpleNamespace

from app.ai.facts import describe_official, describe_place
from app.clock import DAY, HOUR, SRI_LANKA_TIME, now
from app.hazards import UNKNOWN
from app.models import DmcReport, OfficialWarning, Place, PlaceStatus, WarningBoard
from app.services.official import LATEST, OfficialWarnings
from app.store import Collection
from app.store.sqlite import SqliteStore


def warning(kind: str = "flood", hours_left: float = 5, **details) -> OfficialWarning:
    until = int(now() + hours_left * HOUR)
    return OfficialWarning(**{"kind": kind, "rank": 2, "starts": until - DAY, "until": until, "url": "u", **details})


def report(title: str, hours_ago: float = 1) -> DmcReport:
    published = datetime.fromtimestamp(now() - hours_ago * HOUR, SRI_LANKA_TIME).strftime("%Y-%m-%d %H:%M")
    return DmcReport(title=title, kind="river", published=published, url=title)


class FakeReader:
    """Reads a report as a warning for the river it is named after. One with "scan" in its name can't be read."""

    listed = "river"

    def __init__(self, newest_only: bool = False):
        self.newest_only = newest_only

    def withdraws(self, report):
        return "withdrawal" in report.title

    def withdrawn(self, pdf):
        return ["Kala"]

    def reads(self, report):
        return "warning" in report.title

    def read(self, report, pdf):
        if "scan" in report.title:
            raise ValueError
        return warning(river=report.title.split()[0], url=report.url)


def service(reports=(), newest_only=False, division="Galle") -> OfficialWarnings:
    return OfficialWarnings(
        SimpleNamespace(latest=lambda kind, most: list(reports), pdf=lambda url: b"", delayed=False), [FakeReader(newest_only)],
        SimpleNamespace(at=lambda lat, lon: division), Collection(SqliteStore(":memory:"), "official", WarningBoard),
    )


def saved(*warnings: OfficialWarning, hours_ago: float = 0) -> OfficialWarnings:
    made = service()
    made._saved.put(WarningBoard(id=LATEST, time=int(now() - hours_ago * HOUR), warnings=list(warnings)))
    return made


def test_the_newest_warning_for_each_river_counts():
    made = service([report("Kala warning 2"), report("water level"), report("Kala warning 1"), report("Gin warning 1")])
    assert made.save() == 2
    assert [found.url for found in made.current().warnings] == ["Kala warning 2", "Gin warning 1"]


def extended(monkeypatch, *warnings: OfficialWarning) -> WarningBoard:
    """The board when these are the warnings in the reports, newest first."""
    made = service([report(f"{number} warning") for number in range(len(warnings))])
    monkeypatch.setattr(FakeReader, "read", lambda self, report, pdf: warnings[int(report.title.split()[0])])
    made.save()
    return made.current()


def test_a_warning_that_extends_others_is_for_the_first_ones_areas_at_its_own_level(monkeypatch):
    first = warning(hours_left=-1, river="Kala", rank=3, areas={"Galle": 3})
    second = warning(hours_left=2, river="Kala", extends=first.until)
    third = warning(hours_left=9, river="Kala", rank=1, extends=second.until)
    other = warning(hours_left=2, river="Gin", areas={"Chilaw": 2})
    board = extended(monkeypatch, third, other, second, first)
    assert [(found.river, found.areas) for found in board.warnings] == [("Kala", {"Galle": 1}), ("Gin", {"Chilaw": 2})]
    assert not board.unread


def test_a_warning_that_extends_one_not_found_is_unread(monkeypatch):
    first = warning(hours_left=-9, river="Kala", areas={"Galle": 3})
    board = extended(monkeypatch, warning(river="Kala", extends=first.until + HOUR), first)
    assert (board.warnings, [found.title for found in board.unread]) == ([], ["0 warning"])


def test_a_withdrawal_ends_only_earlier_warnings_for_its_rivers():
    made = service([report("Kala withdrawal of warning"), report("Kala warning 1"), report("Gin warning 1")])
    assert made.save() == 1
    assert [found.url for found in made.current().warnings] == ["Gin warning 1"]
    again = service([report("Kala warning 2"), report("Kala withdrawal of warning"), report("Kala warning 1")])
    again.save()
    assert [found.url for found in again.current().warnings] == ["Kala warning 2"]
    assert not again.current().unread


def test_old_reports_are_left_alone():
    assert service([report("Kala warning", hours_ago=80)]).save() == 0


def test_where_each_report_replaces_the_last_only_the_newest_that_can_be_read_counts():
    made = service([report("A scan warning"), report("B warning"), report("C warning")], newest_only=True)
    made.save()
    assert [found.url for found in made.current().warnings] == ["B warning"]
    assert [found.title for found in made.current().unread] == ["A scan warning"]


def test_ended_warnings_go_but_a_landslide_one_stays_for_a_while():
    made = saved(warning(hours_left=-1), warning("landslide", -2), warning("landslide", -13, url="old"), warning("storm"))
    assert [found.kind for found in made.current().warnings] == ["landslide", "storm"]


def test_not_having_read_them_lately_is_said():
    assert not service().current().checked
    assert saved(hours_ago=0.5).current().checked
    assert not saved(hours_ago=2).current().checked


def test_a_place_gets_its_own_level_and_every_storm():
    made = saved(
        warning(rank=3, areas={"Galle": 1, "Chilaw": 3}), warning("landslide", areas={"Kandy": 2}), warning("storm", rank=3)
    )
    assert [(found.kind, found.rank, found.areas) for found in made.at(6, 80)] == [("flood", 1, {}), ("storm", 3, {})]


def test_the_ai_is_told_about_them():
    river, slope = describe_official([], [], [
        warning(river="Kala Oya", areas={"Galle": 1}), warning("landslide", -2, rank=3, text="Beware.")
    ])
    assert re.match(r"Official flood warning for the Kala Oya: amber, in force until .+\. For these DS divisions: Galle \(yellow\)\.", river)
    assert re.match(r"Official landslide warning: red, which ended at .+, and there may be a new one\. Beware\.", slope)


def test_the_ai_is_told_which_kinds_have_no_warning_only_if_they_were_read():
    def facts(checked: bool) -> str:
        return describe_place(PlaceStatus(
            place=Place(name="P", district="Galle", lat=6, lon=80), severity=UNKNOWN, headline="h", reasons=[],
            advice=[], gauge=None, gauge_distance_km=None, rain=None, outlook=None, flood_risk=None, warnings=[],
            met_warnings=[], met_checked=True, official=[warning()], official_checked=checked,
        ))
    assert "No official landslide warning is in force" in facts(True)
    assert "No official flood warning" not in facts(True)
    assert "No official landslide warning" not in facts(False)
