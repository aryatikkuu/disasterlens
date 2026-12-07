"""Outlines of Sri Lanka's districts and DS divisions from geoBoundaries (free, no key). Trimmed
copies are saved in app/data, so nothing is downloaded while the app runs."""

from pathlib import Path

from ..files import read_json, save_json
from .http import get_json

API = "https://www.geoboundaries.org/api/current/gbOpen/LKA/{level}/"
DECIMALS = 4  # about 10 m, plenty for outlines geoBoundaries has already simplified


def load_outlines(file: Path) -> list[tuple[str, dict]]:
    """Each saved area's name and GeoJSON outline."""
    return [(feature["properties"]["name"], feature["geometry"]) for feature in read_json(file)["features"]]


def save_outlines(level: str, file: Path) -> dict:
    """Download every area of one level ("ADM2" is districts, "ADM3" is DS divisions) and save it."""
    about = get_json(API.format(level=level))
    features = get_json(about["simplifiedGeometryGeoJSON"])["features"]
    size = save_json(file, {
        "type": "FeatureCollection",
        "source": f"geoBoundaries, Sri Lanka {level} ({about['boundarySource']})",
        "licence": about["boundaryLicense"],
        "features": [_trimmed(feature) for feature in features],
    })
    return {"areas": len(features), "bytes": size}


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
