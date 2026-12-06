"""Every Department of Meteorology warning we have seen, so the map's slider can show past ones.

The Department's public feed only holds the warnings in force now, so the collect job saves
them every 15 minutes. The history starts on the day the job first ran.
"""

from ..models import MetWarning, SavedMetWarning, now
from ..sources.met_warnings import MetWarnings
from ..store import Collection

DAY = 24 * 3600


class MetArchive:
    """Saves the warnings in force, and finds the ones in force over the last few days."""

    def __init__(self, met: MetWarnings, saved: Collection[SavedMetWarning]):
        self._met = met
        self._saved = saved

    def save(self) -> int:
        """Save (or update) every warning in force now. Returns how many there are."""
        warnings = self._met.current()
        for warning in warnings:
            self._saved.put(SavedMetWarning(id=warning.id, until=warning.until, warning=warning.model_dump_json()))
        return len(warnings)

    def history(self, days: int = 30) -> list[MetWarning]:
        """Saved warnings in force at any time in the last `days`, latest ending first."""
        saved = self._saved.since("until", now() - days * DAY)
        return [MetWarning.model_validate_json(item.warning) for item in saved]
