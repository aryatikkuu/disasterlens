"""Rain forecasts as they were given in the past, from Open-Meteo (free for non-commercial use, CC BY 4.0).

Only used to teach the outlook. They come from ECMWF's model, which the live forecast (weather.py) also
uses outside the Nordic countries.
"""

from datetime import date
from itertools import accumulate

from .http import get_json

URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
RAIN = "precipitation_previous_day1"  # the rain in the hour up to each time, as forecast a day before it
DAY = 24  # hours


class PastForecasts:
    """What the forecast said at any time in the past."""

    def next_day_mm(self, lat: float, lon: float, start: date, end: date) -> dict[int, float]:
        """For every hour, the rain that was expected in the 24 hours after it."""
        hourly = get_json(
            URL, latitude=lat, longitude=lon, hourly=RAIN, models="ecmwf_ifs",
            start_date=start.isoformat(), end_date=end.isoformat(), timeformat="unixtime",
        )["hourly"]
        fallen = list(accumulate(hourly[RAIN]))
        return {time: fallen[i + DAY] - fallen[i] for i, time in enumerate(hourly["time"][:-DAY])}
