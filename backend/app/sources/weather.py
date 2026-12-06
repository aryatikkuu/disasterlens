"""Rain forecasts from MET Norway, Norway's weather service, which covers the world (free, no key).

In return it asks apps to say who they are with a link, to credit it (CC BY 4.0), and not to ask
for the same place again within half an hour.
"""

from datetime import datetime, timedelta

from ..cache import cached
from .http import client

URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
WHO_WE_ARE = "DisasterLens/0.1 https://disasterlens-1cni.onrender.com"
DAY, THREE_DAYS = 24, 72  # hours


class RainForecast:
    """The rain expected at any point."""

    @cached(seconds=30 * 60)
    def rain_mm(self, lat: float, lon: float) -> tuple[float, float]:
        """Total rain expected in the next 24 and 72 hours, in millimetres."""
        response = client.get(URL, params={"lat": lat, "lon": lon}, headers={"User-Agent": WHO_WE_ARE})
        response.raise_for_status()
        periods = _periods(response.json()["properties"]["timeseries"])
        next_day, next_three_days = (
            round(sum(mm for starts, mm in periods if starts < hours), 1) for hours in (DAY, THREE_DAYS)
        )
        return next_day, next_three_days


def _periods(series: list[dict]) -> list[tuple[float, float]]:
    """When each period starts, in hours from now, and its rain. The forecast has overlapping one-hour
    and six-hour periods: each one used starts where the last ended, the shorter first.

    A forecast with missing rain is refused, as it would look like dry weather."""
    periods, end = [], 0.0
    for step in series:
        starts = (_time(step) - _time(series[0])) / timedelta(hours=1)
        if starts < end:
            continue  # already counted
        hours = next((hours for hours in (1, 6) if f"next_{hours}_hours" in step["data"]), None)
        if starts > end or not hours:
            break  # a gap
        periods.append((starts, step["data"][f"next_{hours}_hours"]["details"]["precipitation_amount"]))
        end = starts + hours
    if end < THREE_DAYS:
        raise ValueError(f"The forecast only covers {end} hours")
    return periods


def _time(step: dict) -> datetime:
    return datetime.fromisoformat(step["time"])
