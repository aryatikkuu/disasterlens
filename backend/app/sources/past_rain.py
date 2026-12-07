"""Rain in the past, as it fell and as it was forecast, from Open-Meteo (free for non-commercial use, CC BY 4.0).

Only used to teach the estimates. Both come from ECMWF, whose model the live forecast (weather.py) also uses
outside the Nordic countries.
"""

import time
from datetime import date
from itertools import accumulate
from typing import Any

import httpx

from ..clock import DAY, HOUR
from .http import get_json

FORECASTS = "https://previous-runs-api.open-meteo.com/v1/forecast"
FALLEN = "https://archive-api.open-meteo.com/v1/archive"
AHEAD = "precipitation_previous_day{}"  # the rain in the hour up to each time, as forecast this many days before it
TOO_OFTEN, WAIT = 429, 60  # seconds


class PastForecasts:
    """What the forecast said at any time in the past."""

    def next_mm(self, lat: float, lon: float, start: date, end: date, days: int = 1) -> dict[int, float]:
        """For every hour, the rain that was expected in the 24 hours (or this many days) after it."""
        names = [AHEAD.format(day + 1) for day in range(days)]
        hourly = _ask(
            FORECASTS, latitude=lat, longitude=lon, hourly=",".join(names), models="ecmwf_ifs",
            start_date=start.isoformat(), end_date=end.isoformat(), timeformat="unixtime",
        )["hourly"]
        fallen = [list(accumulate(hourly[name])) for name in names]
        hours = DAY // HOUR
        return {
            time: sum(mm[i + (day + 1) * hours] - mm[i + day * hours] for day, mm in enumerate(fallen))
            for i, time in enumerate(hourly["time"][:-days * hours])
        }


class PastRain:
    """How much rain fell in the past, from ECMWF's ERA5, which works it out for squares about 28 km wide."""

    def daily_mm(self, lat: float, lon: float, start: date, end: date) -> list[float]:
        daily = _ask(
            FALLEN, latitude=lat, longitude=lon, daily="precipitation_sum", models="era5", cell_selection="nearest",
            start_date=start.isoformat(), end_date=end.isoformat(), timezone="Asia/Colombo",
        )["daily"]
        return daily["precipitation_sum"]


def _ask(url: str, **params: Any) -> dict:
    """Ask, and wait whenever it says we ask too often."""
    while True:
        try:
            return get_json(url, **params)
        except httpx.HTTPStatusError as error:
            if error.response.status_code != TOO_OFTEN:
                raise
            time.sleep(WAIT)
