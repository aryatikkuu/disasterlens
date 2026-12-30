"""The Irrigation Department's flood warnings, one river at a time."""

import re

from ...clock import DAY, HOUR
from ...models import DmcReport, OfficialWarning
from ..met_warnings import LEVELS
from ..pdf import text_of
from .reader import CLOCK, AreaReader, moment, search

LONGEST = 2 * DAY  # they last 24 or 48 hours
NAME = r"[A-Z][\w-]+(?: [A-Z][\w-]+)*"
NAMES = rf"({NAME}(?:, {NAME})*(?:,? and {NAME})?)"
DIVISIONS = "Divisional Secretariat Divisions?"
EXTENDED = re.compile(r"extended for a further (\d+) hours")
# The areas of warnings that were extended but never put on the DMC's site, by their river and when they were to end.
UNPOSTED = {
    ("Mundeni Aru", moment("8 December 2026", "3.00 pm")): ["Mahaoya", "Eravur Pattu", "Koralai Pattu"],  # https://adaderana.lk/news/252948
}
AREAS = re.compile(rf"{DIVISIONS} of {NAMES}|the {NAMES} {DIVISIONS}")


def _as_gauges_spell(river: str) -> str:
    return river.replace("River", "Ganga")


class FloodReader(AreaReader):
    listed = "river"
    titles = re.compile("flood warning", re.I)
    newest_only = False  # there is one for each river

    def withdraws(self, report: DmcReport) -> bool:
        return "withdraw" in f"{report.title} {report.url}".lower()

    def withdrawn(self, pdf: bytes) -> list[str]:
        text = re.sub(r"\s+", " ", text_of(pdf))
        listed = search(r"Following River Basins\s*:\s*1\. (.+?) The Hydrology", text)[1]  # "1. Kala Oya 2. Yan Oya"
        rivers = [_as_gauges_spell(name.strip()) for name in re.split(r"\d+\. ", listed)]
        if not all(re.fullmatch(r"[A-Z][a-z]+(?: [A-Z][a-z]+)+", name) for name in rivers):
            raise ValueError(f"Not a list of rivers: {listed[:100]}")
        return rivers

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
        longer = EXTENDED.search(text)
        extends = 0
        if longer and river and "Divisional" not in text:  # it is for the same areas as the warning it extends
            extends = until - int(longer[1]) * HOUR
            names = UNPOSTED.get((river[1], extends), [])
        if extends and not names:
            where = {"rank": rank, "extends": extends}
        else:
            where = self._areas((name, rank) for name in names)
        return OfficialWarning(
            kind="flood", url=report.url, starts=report.time, until=until, river=_as_gauges_spell(river[1]) if river else "",
            **where,
        )
