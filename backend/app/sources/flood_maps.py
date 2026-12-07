"""Where past floods reached, from the Irrigation Department's official flood maps.

Water follows the river and the low land, not a circle, so the best guide to where a
flood will reach is where the same river's floods reached before. These maps cover
15 rivers, mostly floods from 2011 to 2019.
"""

import re
from concurrent.futures import ThreadPoolExecutor

from ..cache import cached
from ..clock import DAY
from ..geo import inside
from ..models import FloodArea
from .http import get_json

URL = (
    "https://services3.arcgis.com/J7ZFXmR8rSmQ3FGf/arcgis/rest/services/"
    "Flood_Map/FeatureServer/{layer}/query"
)
SIMPLIFY_DEGREES = 0.0005  # about 50 m: keeps the shape, and keeps the download small for phones

# Each map's layer in the service, by its river, spelled as the gauge service spells it.
# Rivers without a gauge are kept too, so a place on them can still be checked.
LAYERS = {
    2: "Aththanagalu Oya",
    7: "Deduru Oya",
    12: "Gal Oya",
    17: "Gin Ganga",
    22: "Kala Oya",
    27: "Kelani Ganga",
    32: "Kelani Ganga",
    37: "Kelani Ganga",
    42: "Kalu Ganga",
    47: "Kirama Oya",
    52: "Maha Oya",
    57: "Mahaweli Ganga",
    62: "Malwathu Oya",
    67: "Mee Oya",
    72: "Mundani Aru",
    77: "Nilwala Ganga",
    82: "Yan Oya",
}


class FloodMaps:
    """Reads every official past-flood map once a day."""

    @cached(seconds=DAY)
    def all(self) -> list[FloodArea]:
        with ThreadPoolExecutor(max_workers=6) as pool:
            layers = pool.map(self._layer, LAYERS.items())
        return [area for layer in layers for area in layer]

    def covering(self, lat: float, lon: float) -> list[FloodArea]:
        """The past floods that reached this point."""
        return [area for area in self.all() if inside(lat, lon, area.geometry)]

    def _layer(self, layer_and_basin: tuple[int, str]) -> list[FloodArea]:
        layer, basin = layer_and_basin
        collection = get_json(
            URL.format(layer=layer),
            where="1=1",
            outFields="Flooding_area",
            outSR=4326,
            maxAllowableOffset=SIMPLIFY_DEGREES,
            geometryPrecision=5,
            f="geojson",
        )
        return [
            FloodArea(basin=basin, geometry=feature["geometry"], **_year_and_name(basin, feature["properties"]))
            for feature in collection["features"]
        ]


def _year_and_name(basin: str, properties: dict) -> dict:
    """The year and a tidy name from the map's own label, e.g. "Kelani Ganag Flood 2016 Major" ->
    2016 and "Kelani Ganga flood 2016 (major)". The river comes from our table, as some labels have typos."""
    year, kind = re.search(r"Flood\s+(\d{4})\s*(.*)", properties["Flooding_area"]).groups()
    return {"year": int(year), "name": f"{basin} flood {year}" + (f" ({kind.lower()})" if kind else "")}
