"""Nearest help: hospitals, police and fire stations around a point.

Two interchangeable finders: Google Maps when a key is set, else free OpenStreetMap data.
"""

from typing import Protocol

import httpx

from ..cache import cached
from ..geo import km_between
from ..models import HelpPlace
from .http import client

KINDS = {"hospital": "Hospital", "police": "Police", "fire_station": "Fire station"}
RADIUS_M = 10_000
LIMIT = 10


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
                    "circle": {"center": {"latitude": lat, "longitude": lon}, "radius": RADIUS_M}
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
    """OpenStreetMap through public Overpass servers, trying each until one answers."""

    SERVERS = (
        "https://overpass-api.de/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    )

    @cached(seconds=24 * 3600)
    def near(self, lat: float, lon: float) -> list[HelpPlace]:
        query = (
            f'[out:json][timeout:20];nwr["amenity"~"^({"|".join(KINDS)})$"]'
            f"(around:{RADIUS_M},{lat},{lon});out center 60;"
        )
        for server in self.SERVERS:
            try:
                response = client.post(server, data={"data": query}, timeout=25)
                response.raise_for_status()
                elements = response.json()["elements"]
                break
            except (httpx.HTTPError, ValueError, KeyError):
                continue  # busy or broken server: try the next one
        else:
            return []
        return _nearest_first(lat, lon, [
            HelpPlace(
                kind=KINDS[element["tags"]["amenity"]],
                name=element["tags"].get("name", KINDS[element["tags"]["amenity"]]),
                lat=element.get("lat") or element["center"]["lat"],
                lon=element.get("lon") or element["center"]["lon"],
                distance_km=0,
                phone=element["tags"].get("phone"),
            )
            for element in elements
        ])


def _nearest_first(lat: float, lon: float, places: list[HelpPlace]) -> list[HelpPlace]:
    """Fill in each distance from the point, then keep the closest few."""
    for place in places:
        place.distance_km = km_between(lat, lon, place.lat, place.lon)
    return sorted(places, key=lambda place: place.distance_km)[:LIMIT]
