"""Place names from OpenStreetMap's Nominatim service (free, at most one request a second)."""

import threading
import time

from ..cache import cached
from ..models import Place
from .http import get_json

URL = "https://nominatim.openstreetmap.org"
_turn = threading.Lock()  # one request at a time, a second apart, as the service asks


class Nominatim:
    """Finds places by name, and names the place at a point."""

    @cached(seconds=24 * 3600)
    def search(self, query: str) -> list[Place]:
        results = _polite_get(
            "search", q=query, countrycodes="lk", format="jsonv2", addressdetails=1, limit=5
        )
        return [_to_place(result) for result in results]

    @cached(seconds=24 * 3600)
    def name_of(self, lat: float, lon: float) -> Place:
        result = _polite_get("reverse", lat=lat, lon=lon, format="jsonv2", zoom=14)
        return _to_place(result, lat, lon)


def _polite_get(path: str, **params) -> dict | list:
    """Wait our turn, then make the request."""
    with _turn:
        result = get_json(f"{URL}/{path}", **params)
        time.sleep(1)
    return result


def _to_place(result: dict, lat: float | None = None, lon: float | None = None) -> Place:
    """Keep the short name and the district, e.g. "Kolonnawa", "Colombo"."""
    address = result.get("address", {})
    district = address.get("state_district", "").removesuffix(" District") or None
    name = result.get("name") or result.get("display_name", "Selected place").split(",")[0]
    return Place(
        name=name,
        district=district,
        lat=lat if lat is not None else float(result["lat"]),
        lon=lon if lon is not None else float(result["lon"]),
    )
