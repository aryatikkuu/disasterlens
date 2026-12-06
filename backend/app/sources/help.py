"""Nearest help: hospitals, police and fire stations around a point.

Two interchangeable finders: Google Maps when a key is set, else OpenStreetMap's list for Sri
Lanka. The public servers that answer OpenStreetMap questions are often too busy to ask live, so
the list is downloaded once and saved in app/data. Licence: ODbL 1.0 (© OpenStreetMap
contributors). Refresh it with `python -m app.cli help-places`.
"""

import json
from pathlib import Path
from typing import Protocol

import httpx

from ..cache import cached
from ..geo import km_between
from ..models import HelpPlace
from .http import client

KINDS = {"hospital": "Hospital", "police": "Police", "fire_station": "Fire station"}
RADIUS_KM = 10
LIMIT = 10
FILE = Path(__file__).parent.parent / "data" / "help_places.json"
OVERPASS_SERVERS = (
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
)
# Every hospital, police and fire station inside Sri Lanka, with a middle point for buildings.
SRI_LANKA_QUERY = (
    '[out:json][timeout:170];area["ISO3166-1"="LK"][admin_level=2]->.lk;'
    f'nwr["amenity"~"^({"|".join(KINDS)})$"](area.lk);out center tags;'
)


class HelpFinder(Protocol):
    def near(self, lat: float, lon: float) -> list[HelpPlace]:
        """The closest places of help, nearest first."""


class GooglePlaces:
    """Google Maps Places nearby search (needs GOOGLE_MAPS_API_KEY)."""

    URL = "https://places.googleapis.com/v1/places:searchNearby"
    FIELDS = "places.displayName,places.location,places.types,places.nationalPhoneNumber"

    def __init__(self, api_key: str):
        self._api_key = api_key

    @cached(seconds=24 * 3600)
    def near(self, lat: float, lon: float) -> list[HelpPlace]:
        response = client.post(
            self.URL,
            headers={"X-Goog-Api-Key": self._api_key, "X-Goog-FieldMask": self.FIELDS},
            json={
                "includedTypes": list(KINDS),
                "maxResultCount": LIMIT,
                "rankPreference": "DISTANCE",
                "locationRestriction": {
                    "circle": {"center": {"latitude": lat, "longitude": lon}, "radius": RADIUS_KM * 1000}
                },
            },
        )
        response.raise_for_status()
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


@cached(seconds=10**9)
def _saved() -> list[HelpPlace]:
    """Every saved place of help, read from the file once."""
    places = json.loads(FILE.read_text(encoding="utf-8"))["places"]
    return [HelpPlace(**place, distance_km=0) for place in places]


def _nearest_first(lat: float, lon: float, places: list[HelpPlace]) -> list[HelpPlace]:
    """The closest few within RADIUS_KM, each a copy with its distance from the point."""
    measured = [place.model_copy(update={"distance_km": km_between(lat, lon, place.lat, place.lon)}) for place in places]
    return sorted((place for place in measured if place.distance_km <= RADIUS_KM), key=lambda place: place.distance_km)[:LIMIT]


def build_file() -> dict:
    """Download every hospital, police and fire station in Sri Lanka once and save them.
    Run with: python -m app.cli help-places"""
    places = [_trimmed(element) for element in _overpass(SRI_LANKA_QUERY)]
    FILE.write_text(json.dumps({
        "source": "OpenStreetMap contributors, through the Overpass API",
        "licence": "ODbL 1.0",
        "places": places,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return {"places": len(places), "bytes": FILE.stat().st_size}


def _overpass(query: str) -> list[dict]:
    """Ask each public Overpass server in turn until one answers."""
    for server in OVERPASS_SERVERS:
        try:
            response = client.post(server, data={"data": query}, timeout=180)
            response.raise_for_status()
            return response.json()["elements"]
        except (httpx.HTTPError, ValueError, KeyError):
            continue  # busy or broken server: try the next one
    raise RuntimeError("No Overpass server answered. Try again in a few minutes.")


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
