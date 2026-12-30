"""The official landslide, flood and storm warnings on the DMC's site, which are published as PDF reports.

The collect job reads them every 15 minutes and saves them. Nothing in them is guessed: a report that can't be read
is linked to instead.
"""

import logging

from ..cache import cached
from ..clock import DAY, HOUR, now
from ..models import DmcReport, OfficialWarning, WarningBoard
from ..sources.dmc import DmcReports
from ..sources.ds_divisions import DsDivisions
from ..sources.reports import WarningReader
from ..store import Collection

LATEST = "latest"  # only the latest are kept
LISTED = 30  # reports looked through in each list, as river levels crowd the flood warnings out
RECENT = 3 * DAY  # no warning lasts longer than this
JUST_ENDED = 12 * HOUR  # how long an ended landslide warning is still shown, as slopes stay wet and a new one may come

log = logging.getLogger("uvicorn.error")


class OfficialWarnings:
    """Reads the warnings in the collect job, as that takes a while, and finds the ones for a place."""

    def __init__(
        self, reports: DmcReports, readers: list[WarningReader], divisions: DsDivisions, saved: Collection[WarningBoard]
    ):
        self._reports = reports
        self._readers = readers
        self._divisions = divisions
        self._saved = saved

    def save(self) -> int:
        """Read and save the warnings. Returns how many there are."""
        board = WarningBoard(id=LATEST, time=now())
        newest: dict[tuple, OfficialWarning | None] = {}  # of each kind and river, as the reports come newest first
        for reader in self._readers:
            reports = self._recent(reader)
            for place, report in enumerate(reports):
                if reader.withdraws(report):
                    rivers = self._withdrawn(reader, report)
                    if not rivers:
                        board.unread.append(report)
                    for river in rivers:
                        newest.setdefault((reader, river), None)
                    continue
                warning = self._whole(reader, reports[place:])
                if not warning:
                    board.unread.append(report)
                    continue
                newest.setdefault((reader, warning.river), warning)
                if reader.newest_only:
                    break
        board.warnings = [warning for warning in newest.values() if warning]
        board.delayed = self._reports.delayed
        self._saved.put(board)
        return len(board.warnings)

    def current(self) -> WarningBoard:
        """The warnings in force now, and landslide warnings that have just ended."""
        board = self._saved.get(LATEST) or WarningBoard(id=LATEST, time=0)
        board.checked = now() - board.time < HOUR
        board.warnings = [
            warning for warning in board.warnings
            if warning.until + (JUST_ENDED if warning.kind == "landslide" else 0) > now()
        ]
        return board

    def at(self, lat: float, lon: float) -> list[OfficialWarning]:
        """The warnings for one place, each with its level there. A storm's is for everyone."""
        division = self._divisions.at(lat, lon)
        return [
            warning.model_copy(update={"areas": {}, "rank": warning.areas.get(division, warning.rank)})
            for warning in self.current().warnings
            if division in warning.areas or warning.kind == "storm"
        ]

    def _recent(self, reader: WarningReader) -> list[DmcReport]:
        """The reports a reader can read, newest first."""
        return [
            report for report in self._reports.latest(reader.listed, LISTED)
            if reader.reads(report) and now() - report.time < RECENT
        ]

    def _whole(self, reader: WarningReader, reports: list[DmcReport]) -> OfficialWarning | None:
        """The warning in the first of these reports. If it only extends an earlier one, its areas are that one's,
        which must be for the same river and end just when the extra hours start, so it can't be the wrong one."""
        warning = self._read(reader, reports[0])
        if not warning or not warning.extends:
            return warning
        for place in range(1, len(reports)):
            if reader.withdraws(reports[place]):
                continue
            earlier = self._whole(reader, reports[place:])
            if earlier and (earlier.river, earlier.until) == (warning.river, warning.extends):
                areas = dict.fromkeys(earlier.areas, warning.rank)
                return warning.model_copy(update={"areas": areas, "unplaced": earlier.unplaced})
        return None

    @cached(seconds=DAY)
    def _read(self, reader: WarningReader, report: DmcReport) -> OfficialWarning | None:
        """The warning in a report, or None if it can't be read."""
        pdf = self._reports.pdf(report.url)
        try:
            return reader.read(report, pdf)
        except Exception as error:  # whatever is wrong with the report, people are sent to it
            log.warning("Could not read %s: %s", report.url, error)
            return None

    @cached(seconds=DAY)
    def _withdrawn(self, reader: WarningReader, report: DmcReport) -> list[str]:
        """The rivers whose warnings a report ends, or none if it can't be read."""
        pdf = self._reports.pdf(report.url)
        try:
            return reader.withdrawn(pdf)
        except Exception as error:
            log.warning("Could not read %s: %s", report.url, error)
            return []
