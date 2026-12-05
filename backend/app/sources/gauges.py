"""Live river gauges from the Irrigation Department's public map service.

The service keeps about 7 days of hourly readings for about 40 stations, with each
station's own alert, minor flood and major flood levels.
"""

from ..models import Gauge, Reading
from .http import get_json

URL = (
    "https://services3.arcgis.com/J7ZFXmR8rSmQ3FGf/arcgis/rest/services/"
    "gauges_2_view/FeatureServer/0/query"
)
PAGE_SIZE = 2000


class IrrigationGauges:
    """Reads stations and readings from the official gauge service."""

    def fetch(self, days: float = 1) -> tuple[list[Gauge], list[Reading]]:
        """Every station, and every reading from the last `days` days."""
        gauges: dict[str, Gauge] = {}
        readings = []
        for feature in self._features(days):
            row, point = feature["attributes"], feature["geometry"]
            gauge_id = Gauge.id_for(row["gauge"])
            # Rows come newest first, so the first row of a station has its latest details.
            gauges.setdefault(gauge_id, Gauge(
                id=gauge_id,
                name=row["gauge"],
                basin=row["basin"],
                lat=point["y"],
                lon=point["x"],
                steps=_steps(row),
            ))
            if row["water_level"] is not None:
                readings.append(Reading(
                    gauge_id=gauge_id, time=row["CreationDate"] // 1000, level=row["water_level"]
                ))
        return list(gauges.values()), readings

    def _features(self, days: float) -> list[dict]:
        """All matching rows, one page at a time."""
        features: list[dict] = []
        while True:
            page = get_json(
                URL,
                where=f"CreationDate >= CURRENT_TIMESTAMP - {days}",
                outFields="*",
                orderByFields="CreationDate DESC",
                outSR=4326,
                resultOffset=len(features),
                resultRecordCount=PAGE_SIZE,
                f="json",
            )
            features += page["features"]
            if not page.get("exceededTransferLimit"):
                return features


def _steps(row: dict) -> list[float] | None:
    """The station's three warning levels, or None if it has not published them."""
    steps = [row["alertpull"], row["minorpull"], row["majorpull"]]
    return None if None in steps else steps
