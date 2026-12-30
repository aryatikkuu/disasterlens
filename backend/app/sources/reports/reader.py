"""What every reader of official warnings has in common."""

import re
from abc import ABC, abstractmethod
from collections.abc import Iterable

from ...clock import seconds
from ...models import DmcReport, OfficialWarning
from ..ds_divisions import DsDivisions

CLOCK = r"(\d{1,2}[.:]\d{2}\s*[ap]\.?\s?m)"  # e.g. "11.45 a.m" or "04:00 pm"


class WarningReader(ABC):
    """Reads one kind of official warning."""

    listed: str  # which of the DMC's lists its reports are in
    titles: re.Pattern  # what they are called there, or in their links
    newest_only: bool  # whether each report takes the place of every earlier one

    def reads(self, report: DmcReport) -> bool:
        return bool(self.titles.search(f"{report.title} {report.url}".replace("_", " ")))

    def withdraws(self, report: DmcReport) -> bool:
        """Whether a report ends earlier warnings instead of giving one."""
        return False

    def withdrawn(self, pdf: bytes) -> list[str]:
        """The rivers whose warnings a report ends. Raises a ValueError like `read`."""
        return []

    @abstractmethod
    def read(self, report: DmcReport, pdf: bytes) -> OfficialWarning:
        """The warning in a report. Raises a ValueError if it is not written as expected, so that people are sent
        to the report itself and nothing is guessed."""


class AreaReader(WarningReader):
    """Reads a warning that names the DS divisions it is for."""

    def __init__(self, divisions: DsDivisions):
        self._divisions = divisions

    def _areas(self, named: Iterable[tuple[str, int]]) -> dict:
        """Where a warning is, from each name in it and its level: the DS divisions, and the names not found."""
        areas: dict[str, int] = {}
        unplaced = []
        for name, rank in named:
            places = self._divisions.holding(name)
            areas |= {place: max(rank, areas.get(place, 0)) for place in places}
            unplaced += [] if places else [name]
        if not areas:
            raise ValueError("No area found in the warning.")
        return {"areas": areas, "unplaced": unplaced, "rank": max(areas.values())}


def search(pattern: str, text: str) -> re.Match:
    """Find something a report must have."""
    found = re.search(pattern, text, re.I | re.S)
    if not found:
        raise ValueError(f"Not in the report: {pattern}")
    return found


def moment(day: str, clock: str, layout: str = "%d %B %Y") -> int:
    """A time in a report, e.g. ("10 December 2026", "11.45 a.m"), as seconds since 1970."""
    return seconds(f"{day} {re.sub(r'[^0-9apm]', '', clock.lower())}", f"{layout} %I%M%p")
