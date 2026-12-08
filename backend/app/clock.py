"""Time: how the app counts it, and how people in Sri Lanka read it.

Times are whole seconds since 1970 (UTC), so they sort and compare simply.
"""

import time
from datetime import datetime, timedelta, timezone

HOUR, DAY = 3600, 24 * 3600
SRI_LANKA_TIME = timezone(timedelta(hours=5, minutes=30))


def now() -> int:
    return int(time.time())


def local_time(seconds: int) -> str:
    """A time as people in Sri Lanka read it, e.g. "28/11, 15:03"."""
    return datetime.fromtimestamp(seconds, SRI_LANKA_TIME).strftime("%-d/%-m, %H:%M")


def seconds(text: str, layout: str) -> int:
    """A Sri Lankan time in a report, e.g. ("2026-12-08 12:30", "%Y-%m-%d %H:%M"), as the app counts it."""
    return int(datetime.strptime(text, layout).replace(tzinfo=SRI_LANKA_TIME).timestamp())
