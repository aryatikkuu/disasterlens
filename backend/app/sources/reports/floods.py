"""The Irrigation Department's flood warnings, one river at a time."""

import re

from ...clock import DAY
from ...models import DmcReport, OfficialWarning
from ..met_warnings import LEVELS
from ..pdf import text_of
from .reader import CLOCK, AreaReader, moment, search

LONGEST = 2 * DAY  # they last 24 or 48 hours
NAME = r"[A-Z][\w-]+(?: [A-Z][\w-]+)*"
NAMES = rf"({NAME}(?:, {NAME})*(?:,? and {NAME})?)"
DIVISIONS = "Divisional Secretariat Divisions?"
AREAS = re.compile(rf"{DIVISIONS} of {NAMES}|the {NAMES} {DIVISIONS}")


class FloodReader(AreaReader):
    listed = "river"
    titles = re.compile("flood warning", re.I)
    newest_only = False  # there is one for each river

    def read(self, report: DmcReport, pdf: bytes) -> OfficialWarning:
        text = re.sub(r"\s+", " ", text_of(pdf))
        colour, after = search(r"Colour\s*\W\s*(\w+)(.*)", text).groups()
        river = re.search(r"([A-Z][a-z]+(?: [A-Z][a-z]+)*?)(?: Sub)? [Bb]asin", after)  # "Amban Ganga Sub basin"
        clock, day, month, year = search(rf"Valid till {CLOCK}\.? on (\d+)\w* of (\w+) (\d{{4}})", text).groups()
        until = moment(f"{day} {month} {year}", clock)
        if until <= report.time:  # a mistake in the report, which has happened
            until = report.time + LONGEST
        rank = LEVELS.index(colour.lower()) + 1
        names = [name for found in AREAS.findall(text) for name in re.split(r",? and |, ", found[0] or found[1]) if name]
        return OfficialWarning(
            kind="flood", url=report.url, starts=report.time, until=until, river=river[1].replace("River", "Ganga") if river else "",  # as its gauges spell it
            **self._areas((name, rank) for name in names),
        )
