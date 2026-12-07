"""Nearest help: hospitals, police and fire stations around a point.

Two interchangeable finders: Google Maps when a key is set, else OpenStreetMap's list for Sri
Lanka. The public servers that answer OpenStreetMap questions are often too busy to ask live, so
the list is downloaded once and saved in app/data. Licence: ODbL 1.0 (© OpenStreetMap
contributors). Refresh it with `python -m app.cli help-places`.
"""

from functools import cache
from typing import Protocol

from ..cache import cached
from ..clock import DAY
from ..files import DATA, read_json, save_json
from ..geo import km_between
from ..models import HelpPlace
from . import overpass
from .http import client

KINDS = {"hospital": "Hospital", "police": "Police", "fire_station": "Fire station"}
RADIUS_KM = 10
EACH = 2  # how many of each kind
FILE = DATA / "help_places.json"
# Every hospital, police and fire station inside Sri Lanka, with a middle point for buildings.
QUERY = f'{overpass.IN_SRI_LANKA}nwr["amenity"~"^({"|".join(KINDS)})$"](area.lk);out center tags;'


class HelpFinder(Protocol):
    def near(self, lat: float, lon: float) -> list[HelpPlace]:
        """The closest places of help, nearest first."""


class GooglePlaces:
    """Google Maps Places nearby search (needs GOOGLE_MAPS_API_KEY)."""

    URL = "https://places.googleapis.com/v1/places:searchNearby"
    FIELDS = "places.displayName,places.location,places.types,places.nationalPhoneNumber"

    def __init__(self, api_key: str):
        self._api_key = api_key

    @cached(seconds=DAY)
    def near(self, lat: float, lon: float) -> list[HelpPlace]:
        response = client.post(
            self.URL,
            headers={"X-Goog-Api-Key": self._api_key, "X-Goog-FieldMask": self.FIELDS},
            json={
                "includedTypes": list(KINDS),
                "maxResultCount": 20,
                "rankPreference": "DISTANCE",
                "locationRestriction": {
                    "circle": {"center": {"latitude": lat, "longitude": lon}, "radius": RADIUS_KM * 1000}
                },
            },
        )
        return _nearest_first(lat, lon, [
            HelpPlace(
                kind=next((KINDS[t] for t in place["types"] if t in KINDS), "Help"),
                name=place["displayName"]["text"],
                lat=place["location"]["latitude"],
                lon=place["location"]["longitude"],
                distance_km=0,
                phone=place.get("nationalPhoneNumber"),
            )
            for place in response.json().get("places", [])
        ])


class OpenStreetMap:
    """OpenStreetMap's hospitals, police and fire stations, from the saved copy."""

    def near(self, lat: float, lon: float) -> list[HelpPlace]:
        return _nearest_first(lat, lon, _saved())


@cache
def _saved() -> list[HelpPlace]:
    """Every saved place of help, read from the file once."""
    return [HelpPlace(**place, distance_km=0) for place in read_json(FILE)["places"]]


def _nearest_first(lat: float, lon: float, places: list[HelpPlace]) -> list[HelpPlace]:
    """The closest few of each kind within RADIUS_KM, each a copy with its distance from the point."""
    measured = [place.model_copy(update={"distance_km": km_between(lat, lon, place.lat, place.lon)}) for place in places]
    nearest = sorted((place for place in measured if place.distance_km <= RADIUS_KM), key=lambda place: place.distance_km)
    kinds = [place.kind for place in nearest]
    return [place for i, place in enumerate(nearest) if kinds[:i].count(place.kind) < EACH]


def build_file() -> dict:
    """Download every hospital, police and fire station in Sri Lanka once and save them.
    Run with: python -m app.cli help-places"""
    places = [_trimmed(element) for element in overpass.ask(QUERY)]
    size = save_json(FILE, {
        "source": "OpenStreetMap contributors, through the Overpass API",
        "licence": "ODbL 1.0",
        "places": places,
    })
    return {"places": len(places), "bytes": size}


def _trimmed(element: dict) -> dict:
    """Keep only what the app shows. Buildings have a middle point instead of their own."""
    tags = element["tags"]
    kind = KINDS[tags["amenity"]]
    point = element.get("center", element)
    return {
        "kind": kind,
        "name": tags.get("name", kind),
        "lat": round(point["lat"], 5),
        "lon": round(point["lon"], 5),
        "phone": tags.get("phone"),
    }
