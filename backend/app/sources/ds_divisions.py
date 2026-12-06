"""Divisional Secretariat (DS) division outlines, so warnings that name DS divisions can be
matched to places and drawn on the map.

From geoBoundaries (Sri Lanka, ADM3), made by OCHA from the Survey Department of Sri Lanka's
boundaries. Licence: Creative Commons Attribution 3.0 IGO. A trimmed copy is saved in app/data;
refresh it with `python -m app.cli ds-divisions`.
"""

import json
import re
from pathlib import Path

from ..cache import cached
from .http import get_json

API = "https://www.geoboundaries.org/api/current/gbOpen/LKA/ADM3/"
FILE = Path(__file__).parent.parent / "data" / "ds_divisions.geojson"
DECIMALS = 4  # about 10 m, plenty for outlines geoBoundaries has already simplified
# Names warnings have used instead of a DS division's own name, each checked on the map.
ALIASES = {
    "Mullaitivu": "Maritimepattu",  # the town, which lies in Maritimepattu
    "Avissawella": "Seethawaka",  # the town, which lies in Seethawaka
    "Kesdewa": "Kesbewa",  # a typo
}


class DsDivisions:
    """Finds a DS division's outline by name, allowing for different English spellings."""

    def outline(self, name: str) -> dict | None:
        """The GeoJSON outline of the DS division with this name, or None if none matches."""
        exact, similar = _indexes()
        name = ALIASES.get(name, name)
        return exact.get(letters(name)) or similar.get(_sounds(name))


@cached(seconds=10**9)
def _indexes() -> tuple[dict, dict]:
    """Every outline by its name's letters, and by how its name sounds where that is unique
    (three pairs, such as Galgamuwa and Galigamuwa, sound alike, so they need the exact name)."""
    divisions = json.loads(FILE.read_text())["features"]
    exact = {letters(division["properties"]["name"]): division["geometry"] for division in divisions}
    by_sound: dict[str, list[dict]] = {}
    for division in divisions:
        by_sound.setdefault(_sounds(division["properties"]["name"]), []).append(division["geometry"])
    return exact, {sound: found[0] for sound, found in by_sound.items() if len(found) == 1}


def letters(name: str) -> str:
    """e.g. "Nuwara Eliya" -> "nuwaraeliya"."""
    return re.sub(r"[^a-z]", "", name.lower())


def _sounds(name: str) -> str:
    """Roughly how a Sinhala or Tamil name sounds, as English spellings differ: "th" is "t",
    "v" is "w", a nasal before b, d or g may be left out, double letters count once, vowels
    after the first letter are ignored, and so is a closing "Korale" (an old word for the area).
    So "Tissamaharama" matches "Thissamaharama", and "Ambangamuwa Korale" matches "Ambagamuwa"."""
    sound = letters(name).removesuffix("korale").replace("th", "t").replace("dh", "d").replace("v", "w")
    sound = re.sub(r"[nm](?=[bdg])", "", sound)
    sound = sound[:1] + re.sub(r"[aeiou]", "", sound[1:])
    return re.sub(r"(.)\1+", r"\1", sound)


def build_file() -> dict:
    """Download the outlines once and save each DS division's name and outline.
    Run with: python -m app.cli ds-divisions"""
    about = get_json(API)
    features = get_json(about["simplifiedGeometryGeoJSON"])["features"]
    FILE.write_text(json.dumps({
        "type": "FeatureCollection",
        "source": f"geoBoundaries, Sri Lanka ADM3 ({about['boundarySource']})",
        "licence": about["boundaryLicense"],
        "features": [_trimmed(feature) for feature in features],
    }, separators=(",", ":")))
    return {"divisions": len(features), "bytes": FILE.stat().st_size}


def _trimmed(feature: dict) -> dict:
    """Keep only the name and the outline, rounded to about 10 m."""
    geometry = feature["geometry"]
    return {
        "type": "Feature",
        "properties": {"name": feature["properties"]["shapeName"]},
        "geometry": {"type": geometry["type"], "coordinates": _rounded(geometry["coordinates"])},
    }


def _rounded(coordinates: list | float) -> list | float:
    return round(coordinates, DECIMALS) if isinstance(coordinates, float) else [_rounded(c) for c in coordinates]
