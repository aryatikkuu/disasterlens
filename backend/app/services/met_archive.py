"""The Department of Meteorology's warnings, kept: the ones in force now, and past ones.

The Department's public feed only holds the warnings in force now, and often turns away busy
callers. So the collect job saves them every 15 minutes. The map's slider shows past ones from
the day it first ran, and when the feed is busy, the saved copies stand in for it.
"""

import httpx

from ..clock import DAY, HOUR, now
from ..models import MetWarning, SavedMetWarning
from ..sources.met_warnings import MetWarnings
from ..store import Collection


class MetArchive:
    """Saves the warnings in force, and finds them again for past days or when the feed is busy."""

    def __init__(self, met: MetWarnings, saved: Collection[SavedMetWarning]):
        self._met = met
        self._saved = saved
        self._read_at = 0  # when the feed last answered

    def save(self) -> int:
        """Save (or update) every warning in force now. Returns how many there are."""
        warnings = self._read()
        for warning in warnings:
            self._saved.put(SavedMetWarning(id=warning.id, until=warning.until, warning=warning.model_dump_json()))
        return len(warnings)

    def in_force(self) -> list[MetWarning]:
        """The warnings in force now: from the feed, or, while it is busy, the saved ones that
        have started and not yet ended."""
        try:
            return self._read()
        except (httpx.HTTPError, ValueError):
            moment = now()
            return [warning for warning in self._kept(ending_after=moment) if warning.starts <= moment]

    def up_to_date(self) -> bool:
        """Whether the feed answered in the last hour. If not, there may be warnings we have not seen."""
        return now() - self._read_at < HOUR

    def history(self, days: int = 30) -> list[MetWarning]:
        """Saved warnings in force at any time in the last `days`, latest ending first."""
        return self._kept(ending_after=now() - days * DAY)

    def _read(self) -> list[MetWarning]:
        warnings = self._met.current()
        self._read_at = now()
        return warnings

    def _kept(self, ending_after: int) -> list[MetWarning]:
        return [MetWarning.model_validate_json(item.warning) for item in self._saved.since("until", ending_after)]
