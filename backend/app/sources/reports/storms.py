"""The Department of Meteorology's bulletins on cyclones, and on the low pressure areas and depressions that can
become one."""

import re

from ...models import DmcReport, OfficialWarning, StormPoint
from ..pdf import text_of
from .reader import CLOCK, WarningReader, moment, search

ACTIONS = ("be aware", "be prepared", "take action")  # what yellow, amber and red warnings ask for
DAY_AND_TIME = rf"(\d+ \w+ \d{{4}}) {CLOCK}"
PATH = re.compile(rf"(\d{{4}}-\d\d-\d\d) {CLOCK}\.? (\d+\.?\d*)/(\d+\.?\d*)")
# What it says about the storm, and then about the sea, without the maps and tables between and after them.
ABOUT = re.compile(r"!\s*(.+?)(?: The wind speed in the sea areas marked| www\.|$)")
SEA = re.compile(r"Sea Areas Around the Island (.+?)(?: Next bulletin|$)")


class StormReader(WarningReader):
    listed = "weather"
    titles = re.compile(r"depression|cyclon|low.?pressure", re.I)
    newest_only = True

    def read(self, report: DmcReport, pdf: bytes) -> OfficialWarning:
        text = re.sub(r"\s+", " ", text_of(pdf))
        text = text[search("Issued at", text).start():]  # the English part
        times = search(rf"Valid From {DAY_AND_TIME}\.? Valid Until {DAY_AND_TIME}", text)
        action = search("|".join(ACTIONS), text)
        body = text[action.end():]
        return OfficialWarning(
            kind="storm", url=report.url, rank=ACTIONS.index(action[0].lower()) + 1,
            starts=moment(*times.group(1, 2)), until=moment(*times.group(3, 4)),
            text=" ".join(found[1] for found in (ABOUT.match(body), SEA.search(body)) if found),
            path=[
                StormPoint(time=moment(day, clock, "%Y-%m-%d"), lat=float(lat), lon=float(lon))
                for day, clock, lat, lon in PATH.findall(body)
            ],
        )
