"""Adding up MET Norway's forecast, where missing rain must never look like dry weather."""

from datetime import datetime, timedelta, timezone

import httpx
import pytest

from app.sources import weather
from app.sources.weather import RainForecast

START = datetime(2026, 12, 6, 17, tzinfo=timezone.utc)


def step(hour: int, **rain: float) -> dict:
    data = {name: {"details": {"precipitation_amount": mm}} for name, mm in rain.items()}
    return {"time": (START + timedelta(hours=hour)).isoformat(), "data": data}


# As the real forecast: hourly for 60 hours, each hour also giving the next six, then only six-hourly.
HOURLY = [step(hour, next_1_hours=1.0, next_6_hours=6.0) for hour in range(60)]
SIX_HOURLY = [step(hour, next_6_hours=12.0) for hour in range(60, 120, 6)]


@pytest.fixture
def forecast(monkeypatch):
    """Ask for a forecast made of these steps."""

    def ask(series: list[dict]) -> tuple[float, float]:
        answer = httpx.Response(
            200, json={"properties": {"timeseries": series}}, request=httpx.Request("GET", weather.URL)
        )
        monkeypatch.setattr(weather.client, "get", lambda url, **kwargs: answer)
        return RainForecast().rain_mm(7.5, 81.3)

    return ask


def test_each_hour_is_counted_once(forecast):
    assert forecast(HOURLY + SIX_HOURLY) == (24.0, 60 * 1.0 + 2 * 12.0)


@pytest.mark.parametrize("series", [
    [],
    HOURLY,  # ends too soon
    HOURLY[:10] + HOURLY[20:] + SIX_HOURLY,  # hours missing in the middle
    [step(hour) for hour in range(100)],  # no rain given at all
])
def test_a_forecast_with_missing_rain_is_refused(forecast, series):
    with pytest.raises(ValueError):
        forecast(series)
