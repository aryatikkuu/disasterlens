"""Rain forecasts from Open-Meteo (free, no key)."""

from ..cache import cached
from .http import get_json

URL = "https://api.open-meteo.com/v1/forecast"


class OpenMeteo:
    """Hourly rain forecast for any point."""

    @cached(seconds=30 * 60)
    def rain_mm(self, lat: float, lon: float) -> tuple[float, float]:
        """Total rain expected in the next 24 and 72 hours, in millimetres."""
        hourly = get_json(
            URL, latitude=lat, longitude=lon, hourly="precipitation", forecast_hours=72
        )["hourly"]["precipitation"]
        hours = [mm or 0 for mm in hourly]
        return round(sum(hours[:24]), 1), round(sum(hours), 1)
