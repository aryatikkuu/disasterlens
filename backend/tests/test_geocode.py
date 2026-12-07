"""Finding and naming places from the saved list, without any public service."""

import httpx
import pytest

from app.sources import geocode
from app.sources.geocode import Geocoder


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Nominatim is down, and nobody has to wait a second for it."""

    def refuse(url, **params):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(geocode, "get_json", refuse)
    monkeypatch.setattr(geocode.time, "sleep", lambda seconds: None)


@pytest.mark.parametrize("query", ["Ratnapura", "rathnapura", " RATNAPURA "])
def test_a_town_is_found_however_it_is_spelled(query):
    first, *_ = Geocoder().search(query)
    assert (first.name, first.district) == ("Ratnapura", "Ratnapura")


def test_towns_are_found_by_their_sinhala_name_and_the_start_of_their_name():
    assert Geocoder().search("කොළඹ")[0].name == "Colombo"
    assert Geocoder().search("Colo")[0].name == "Colombo"


def test_nothing_is_looked_up_online_while_a_name_is_being_typed(monkeypatch):
    monkeypatch.setattr(geocode, "_online", lambda query: pytest.fail("asked online"))
    assert Geocoder().search("Colo", typing=True)[0].name == "Colombo"
    assert Geocoder().search("Xyzzy", typing=True) == []


def test_an_unlisted_name_finds_nothing_while_the_online_search_is_down():
    assert Geocoder().search("Xyzzy") == []


def test_a_point_gets_its_nearest_town_and_the_district_it_is_in():
    mahaoya = Geocoder().name_of(7.531, 81.357)
    assert (mahaoya.name, mahaoya.district) == ("Mahaoya", "Ampara")
    at_sea = Geocoder().name_of(6.0, 79.6)
    assert at_sea.near and at_sea.district


def test_a_place_has_its_sinhala_and_tamil_names():
    assert Geocoder().search("Colombo")[0].names == {"si": "කොළඹ", "ta": "கொழும்பு"}


def test_districts_are_spelled_as_the_met_department_spells_them():
    assert Geocoder().name_of(7.4867, 80.3647).district == "Kurunegala"  # not "Kurunǣgala"
