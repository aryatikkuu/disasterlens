"""Which rivers may rise in the next 24 hours, and how that was learnt and tested."""

from types import SimpleNamespace

import pytest

from app.ai.drafter import WarningDrafter
from app.clock import DAY, HOUR, now
from app.hazards import FLOOD
from app.models import Draft, Gauge, GaugeStatus, Outlook, WarningText
from app.services.outlook import LIKELY, LOW, POSSIBLE, OutlookService, in_words, lessons, signs
from app.services.outlook_training import Moment, _rises, _test, _two_months
from app.sources.geocode import Geocoder
from app.store import Collection
from app.store.sqlite import SqliteStore
from tests.fakes import FakeGemini


def chance(level: float = 1.0, rise: float = 0.0, rain: float = 0.0) -> float:
    """For a river that is usually at 1 m, with Alert at 5 m."""
    return lessons().chance(signs(5, 1, level, rise, rain, rain))


def test_a_higher_or_faster_river_and_more_rain_make_a_rise_more_likely():
    assert chance() < chance(level=3) < chance(level=3, rise=0.2) < chance(level=3, rise=0.2, rain=60)
    assert in_words(chance()) == LOW
    assert in_words(chance(level=4.5, rise=0.2, rain=80)) == LIKELY


def test_a_freak_reading_does_not_decide_everything():
    assert chance(level=-500) == chance(level=-50)


def status(gauge_id: str, level: float, hours: int = 1) -> GaugeStatus:
    gauge = Gauge(id=gauge_id, name=gauge_id, basin="R", lat=7, lon=80, steps=[5, 6, 7], district="Galle")
    return GaugeStatus(
        gauge=gauge, time=now() - hours * HOUR, level=level, severity=FLOOD.assess(level, gauge.steps),
        rise_per_hour=0, fresh=hours <= 6,
    )


@pytest.fixture
def service(monkeypatch):
    """Four gauges on one river, usually at 1 m, with rain on the way."""
    taught = lessons().model_copy(update={"usual": dict.fromkeys(("calm", "filling", "high", "silent"), 1.0)})
    monkeypatch.setattr("app.services.outlook.lessons", lambda: taught)
    rivers = [status("calm", 1), status("filling", 4), status("high", 5.5), status("silent", 4, hours=10), status("new", 4)]
    return OutlookService(
        SimpleNamespace(current=lambda: rivers), SimpleNamespace(rain_mm=lambda lat, lon: (30.0, 30.0)),
        SimpleNamespace(everywhere=lambda: []), Geocoder(), Collection(SqliteStore(":memory:"), "outlook", Outlook),
    )


def test_only_rivers_at_a_normal_level_now_are_estimated_likeliest_first(service):
    assert service.current() is None
    assert service.save() == 2  # not the high one, the silent one, or one it has learnt nothing about
    outlook = service.current()
    assert [(river.gauge.id, river.chance) for river in outlook.rivers] == [("filling", POSSIBLE), ("calm", LOW)]
    assert [river.gauge.id for river in outlook.rising()] == ["filling"]
    assert str(outlook.rivers[0].text) == "The R at filling could rise to Alert level."
    assert service.at(outlook.rivers[1].gauge).chance == LOW
    assert service.at(status("high", 5.5).gauge) is None


def test_every_district_has_its_rain(service):
    service.save()
    rain = service.current().rain
    assert len(rain) == 25
    assert all(town.place.name == town.place.district and town.mm == 30 for town in rain)


def test_an_old_estimate_is_not_shown(service, monkeypatch):
    service.save()
    monkeypatch.setattr("app.services.outlook.now", lambda: now() + 2 * HOUR)
    assert service.current() is None


def test_an_early_notice_is_drafted_only_when_a_river_may_rise(service):
    text = WarningText(level="alert", districts=[], en="It is at 4 now.", si="s", ta="t", si_back="", ta_back="")
    gemini = FakeGemini(text)
    drafter = WarningDrafter(gemini, None, None, service, None, None, None, FLOOD)
    with pytest.raises(ValueError, match="No river"):
        drafter.from_outlook()
    service.save()
    draft = drafter.from_outlook()
    assert isinstance(draft, Draft) and draft.unknown_numbers == []
    assert "The R at filling could rise to Alert level." in gemini.prompts[0]
    assert "calm" not in gemini.prompts[0]


def test_what_was_learnt_covers_the_gauges_and_says_how_well_it_did():
    assert len(lessons().usual) > 30
    assert len(lessons().weights) == len(signs(5, 1, 1, 0, 0, 0))
    assert "rises to Alert level coming" in str(lessons().tested[0])


def test_a_rise_is_counted_once_until_the_river_has_been_lower_for_a_day():
    levels = [(0, 1), (HOUR, 5), (2 * HOUR, 4), (3 * HOUR, 5), (30 * HOUR, 5.1)]
    assert list(_rises(levels, alert=5)) == [HOUR, 30 * HOUR]


def test_it_is_scored_on_the_rises_it_said_were_coming():
    gauge = Gauge(id="g", name="G", basin="R", lat=7, lon=80, steps=[5, 6, 7])
    first, second = 10 * DAY, 20 * DAY
    river = [(time, 5.0 if time in (first, first + HOUR, second, second + HOUR) else 1.0) for time in range(0, 30 * DAY, HOUR)]
    moments = [Moment("g", time, [], rose) for time, rose in (
        (5 * DAY, False), (first - 12 * HOUR, True), (first - 6 * HOUR, True), (second - 6 * HOUR, True)
    )]
    tested, _ = _test([gauge], {"g": river}, moments, [0.3, 0.3, 0.6, 0.1])
    assert [str(fact) for fact in tested] == [
        "Tested on a year of past readings, it saw 1 of 2 rises to Alert level coming, usually about 12 hours before.",
        "When it said Possible, the river rose 50 times out of 100. When it said Likely, 100 times.",
    ]


def test_all_of_cyclone_ditwah_is_tested_together():
    november, december, january = 1764000000, 1765000000, 1768000000
    assert _two_months(november) == _two_months(december) != _two_months(january)
