"""Which areas may flood in the next 3 days, and the past rain and floods that was learnt from."""

import io
import zipfile
from datetime import date
from types import SimpleNamespace

import pytest

from app.ai.facts import describe_outlook
from app.clock import now
from app.geo import inside, middle
from app.hazards import FLOOD, UNKNOWN
from app.models import Gauge, GaugeStatus, Outlook, RiverOutlook, phrase
from app.services.flood_risk import LEVELS, FloodRiskService, lessons
from app.services.outlook import LOW
from app.sources import past_floods, past_rain
from app.sources.ds_divisions import DsDivisions
from app.sources.past_floods import FloodRecords, PastFlood
from app.sources.past_rain import PastForecasts

RATNAPURA, COLOMBO = (6.6858, 80.4036), (6.9497, 79.8608)
NORMAL, ALERT, MINOR, MAJOR = FLOOD.levels


def service(rain_mm: float = 0.0, river=NORMAL) -> FloodRiskService:
    """With this much rain coming everywhere in 3 days, and a river at this level in Ratnapura."""
    lat, lon = RATNAPURA
    status = GaugeStatus(
        gauge=Gauge(id="g", name="G", basin="Kalu Ganga", lat=lat, lon=lon), time=now(), level=1, severity=river,
        rise_per_hour=0, fresh=True,
    )
    return FloodRiskService(
        DsDivisions(), SimpleNamespace(rain_mm=lambda lat, lon: (0.0, rain_mm)),
        SimpleNamespace(current=lambda: [status]),
    )


def risk_at(spot: tuple[float, float], level=NORMAL, **case) -> str:
    return service(**case).at(*spot, level).risk.key


def test_more_rain_is_more_risk():
    assert [risk_at(RATNAPURA, rain_mm=mm) for mm in (5, 60, 250)] == ["low", "medium", "high"]


def test_a_place_that_floods_often_needs_less_rain():
    steps = {area.place.name: area.rain_steps for area in lessons().areas}
    assert steps["Ratnapura"][0] < steps["Mihinthale"][0]
    assert all(0 < medium < high for medium, high in steps.values())


@pytest.mark.parametrize("level, risk", [(NORMAL, "low"), (ALERT, "medium"), (MINOR, "high"), (MAJOR, "high")])
def test_a_high_river_raises_the_risk_only_in_its_own_area(level, risk):
    assert risk_at(RATNAPURA, river=level) == risk
    assert risk_at(COLOMBO, river=level) == "low"


def test_a_place_s_own_warning_level_counts():
    assert [risk_at(COLOMBO, level=level) for level in (UNKNOWN, ALERT, MAJOR)] == ["low", "medium", "high"]


def test_a_place_s_own_rain_counts_when_it_is_more_than_its_area_s():
    """The area's rain is asked for once in a big square, which at the coast can be mostly sea."""
    risks = FloodRiskService(
        DsDivisions(), SimpleNamespace(rain_mm=lambda lat, lon: (0.0, 250.0 if (lat, lon) == COLOMBO else 5.0)),
        SimpleNamespace(current=list),
    )
    here = risks.at(*COLOMBO, NORMAL)
    assert (here.risk.key, here.rain_mm) == ("high", 250)


def test_at_sea_there_is_no_estimate():
    assert service().at(6.0, 79.0, NORMAL) is None


def test_every_area_is_listed_the_most_at_risk_first():
    risks = service(rain_mm=60, river=MINOR).everywhere()
    assert len(risks) == 330
    assert risks[0].area.name == "Ratnapura" and risks[0].risk == LEVELS[2]
    assert [risk.risk.rank for risk in risks] == sorted((risk.risk.rank for risk in risks), reverse=True)


def test_what_was_learnt_matches_the_map():
    divisions = DsDivisions().all()
    assert {area.place.name for area in lessons().areas} == set(divisions)
    assert all(area.place.district for area in lessons().areas)
    assert inside(*middle(divisions["Ratnapura"]), divisions["Ratnapura"])


def test_the_ai_is_told_which_areas_are_at_risk():
    gauge = Gauge(id="g", name="G", basin="R", lat=7, lon=80, steps=[5, 6, 7])
    river = RiverOutlook(gauge=gauge, level=1, rain_mm=0, chance=LOW, text=phrase("It stays low."))
    outlook = Outlook(id="latest", time=now(), rivers=[river], tested=[], areas=service(river=MINOR).everywhere())
    facts = describe_outlook(outlook)
    assert "High risk: Ratnapura (Ratnapura District)." in facts and "Colombo" not in facts


def test_only_floods_with_a_day_and_an_area_are_taken_from_the_records(monkeypatch):
    def record(**fields: str) -> str:
        return "<TR>" + "".join(f"<{name}>{value}</{name}>" for name, value in fields.items()) + "</TR>"

    day = {"fechano": "2016", "fechames": "5", "fechadia": "15"}
    records = [
        record(evento="FLOOD", name2="Islands North (Kayts)", **day),
        record(evento="FLOOD", name2="", **day),
        record(evento="FLOOD", name2="Kolonnawa", **day | {"fechadia": "0"}),
        record(evento="DROUGHT", name2="Kolonnawa", lugar="FLOOD PLAIN", **day),
    ]
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as file:
        file.writestr(past_floods.FILE, "<DI><fichas>" + "".join(records) + "</fichas></DI>")
    monkeypatch.setattr(past_floods.client, "get", lambda url: SimpleNamespace(content=archive.getvalue()))
    assert FloodRecords().fetch() == [PastFlood("Islands North", date(2016, 5, 15))]


def test_each_day_of_a_past_forecast_is_as_it_was_given(monkeypatch):
    """1 mm an hour was expected for the first day, and 2 mm for the second."""
    hours = 96
    hourly = {"time": [hour * 3600 for hour in range(hours)]} | {
        f"precipitation_previous_day{day}": [float(day)] * hours for day in (1, 2)
    }
    monkeypatch.setattr(past_rain, "get_json", lambda url, **params: {"hourly": hourly})
    forecasts = PastForecasts().next_mm(7, 80, date(2026, 1, 1), date(2026, 1, 4), days=2)
    assert len(forecasts) == hours - 48 and set(forecasts.values()) == {24 * 1.0 + 24 * 2.0}
