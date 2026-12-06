"""Past readings of the same gauges, saved hourly by the open lk_irrigation project.

github.com/nuuuwan/lk_irrigation copies the Irrigation Department's readings every hour,
so we can show a month of history from day one, longer than the official 7 days.
"""

from datetime import datetime, timedelta, timezone

from ..models import Gauge, Reading
from .http import get_json

DATA = "https://raw.githubusercontent.com/nuuuwan/lk_irrigation/main/data"
LAST_28_DAYS = f"{DATA}/alert_data.last_28_days.json"
SINCE_NOVEMBER_2025 = f"{DATA}/alert_data.all.json"
SRI_LANKA_TIME = timezone(timedelta(hours=5, minutes=30))  # the file's dates are local time


class OpenHistory:
    """Reads a history file: station name -> day -> time -> level."""

    def fetch(self, url: str = LAST_28_DAYS) -> list[Reading]:
        stations = get_json(url)["event_data"]
        return [
            Reading(gauge_id=Gauge.id_for(name), time=_to_time(day, clock), level=level)
            for name, days in stations.items()
            for day, levels in days.items()
            for clock, level in levels.items()
            if level is not None
        ]


def _to_time(day: str, clock: str) -> int:
    """("20261205", "220316") in Sri Lanka time -> seconds since 1970."""
    local = datetime.strptime(day + clock, "%Y%m%d%H%M%S").replace(tzinfo=SRI_LANKA_TIME)
    return int(local.timestamp())
