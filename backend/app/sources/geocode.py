"""Place names: finds towns and villages by name, and names the place at a point.

Both use a saved list of Sri Lanka's towns and villages and its district outlines, so they work
even when public services turn us away. Only a name that is not on the list is looked up online,
with Nominatim (free, at most one request a second).

All of it is from OpenStreetMap, the outlines through geoBoundaries (ADM2). Licence: ODbL 1.0
(© OpenStreetMap contributors). Refresh it with `python -m app.cli place-names`.
"""

import json
import threading
import time
from pathlib import Path

import httpx

from ..cache import cached
from ..geo import inside, km_between
from ..models import Place
from ..spelling import by_language, letters, sounds
from . import overpass
from .http import get_json
from .outlines import load_outlines, save_outlines

DATA = Path(__file__).parent.parent / "data"
TOWNS_FILE, DISTRICTS_FILE = DATA / "towns.json", DATA / "districts.geojson"
KINDS = ("city", "town", "suburb", "village", "quarter", "neighbourhood", "hamlet", "locality")  # biggest first
TOWNS_QUERY = f'{overpass.IN_SRI_LANKA}node["place"~"^({"|".join(KINDS)})$"]["name"](area.lk);out;'
NOMINATIM = "https://nominatim.openstreetmap.org/search"
LIMIT = 5
HERE_KM = 2  # further than this from the nearest town or village, a place is only near it
DAY, FOREVER = 24 * 3600, 10**9
_turn = threading.Lock()  # one online request at a time, a second apart, as Nominatim asks


class Geocoder:
    """Finds places by name, and names the place at a point."""

    def search(self, query: str) -> list[Place]:
        return _by_name(query) or _online(query)

    def main_towns(self) -> list[Place]:
        """Each district's main town. Every district in Sri Lanka is named after it."""
        return [_by_name(district)[0] for district, _ in _districts()]

    @cached(seconds=DAY)
    def name_of(self, lat: float, lon: float) -> Place:
        km, nearest = min(
            ((km_between(lat, lon, town.lat, town.lon), town) for town, _ in _towns()), key=lambda found: found[0]
        )
        return nearest.model_copy(update={
            "near": km > HERE_KM,
            "district": _district_at(lat, lon) or nearest.district,  # just off the coast, use the nearest town's
            "lat": lat,
            "lon": lon,
        })


def _by_name(query: str) -> list[Place]:
    """Saved towns and villages with this name, then ones starting with it or, if there are
    none, ones that sound like it. Bigger places come first in each."""
    wanted, sound = _key(query), sounds(query)
    exact = [town for town, keys in _towns() if wanted in keys]
    longer = [town for town, keys in _towns() if wanted not in keys and any(key.startswith(wanted) for key in keys)]
    alike = [town for town, keys in _towns() if sound and sound in map(sounds, keys)]
    return (exact + longer or alike)[:LIMIT]


@cached(seconds=DAY)
def _online(query: str) -> list[Place]:
    """Look a name up with Nominatim. Finds nothing while it is busy; the map can still be tapped."""
    with _turn:
        try:
            results = get_json(NOMINATIM, q=query, countrycodes="lk", format="jsonv2", limit=LIMIT)
        except (httpx.HTTPError, ValueError):
            return []
        finally:
            time.sleep(1)
    return [
        Place(name=result["display_name"].split(",")[0], district=_district_at(lat, lon), lat=lat, lon=lon)
        for result in results
        for lat, lon in [(float(result["lat"]), float(result["lon"]))]
    ]


@cached(seconds=FOREVER)
def _towns() -> list[tuple[Place, list[str]]]:
    """Every saved town and village, biggest first, with the keys its names are found by."""
    towns = json.loads(TOWNS_FILE.read_text(encoding="utf-8"))["towns"]
    return [
        (Place(**town, names=by_language(also)), [_key(name) for name in (town["name"], *also)])
        for town in towns
        for also in [town.get("also", [])]
    ]


@cached(seconds=FOREVER)
def _districts() -> list[tuple[str, dict]]:
    return [(name.removesuffix(" District"), outline) for name, outline in load_outlines(DISTRICTS_FILE)]


def _district_at(lat: float, lon: float) -> str | None:
    return next((name for name, outline in _districts() if inside(lat, lon, outline)), None)


def _key(name: str) -> str:
    """A name as it is compared: its letters in English, or as written in Sinhala or Tamil."""
    return letters(name) or name.strip()


def build_file() -> dict:
    """Download Sri Lanka's district outlines, towns and villages once and save them.
    Run with: python -m app.cli place-names"""
    districts = save_outlines("ADM2", DISTRICTS_FILE)["areas"]
    elements = sorted(overpass.ask(TOWNS_QUERY), key=lambda element: KINDS.index(element["tags"]["place"]))
    TOWNS_FILE.write_text(json.dumps({
        "source": "OpenStreetMap contributors, through the Overpass API",
        "licence": "ODbL 1.0",
        "towns": [_trimmed(element) for element in elements],
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return {"towns": len(elements), "bytes": TOWNS_FILE.stat().st_size, "districts": districts}


def _trimmed(element: dict) -> dict:
    """Keep the English name, any other names, where it is, and its district."""
    tags, lat, lon = element["tags"], round(element["lat"], 4), round(element["lon"], 4)
    name = tags.get("name:en", tags["name"])
    also = sorted({tags[key] for key in ("name", "name:si", "name:ta") if key in tags} - {name})
    return {"name": name, "lat": lat, "lon": lon, "district": _district_at(lat, lon)} | ({"also": also} if also else {})
