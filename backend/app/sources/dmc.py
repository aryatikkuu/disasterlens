"""Official reports from the Disaster Management Centre (dmc.gov.lk), published as PDFs.

Some hosts can't reach that site. The reports are then read from a public copy of it on GitHub, which is made about
every 2 hours."""

import csv
import html
import io
import logging
import re

import httpx

from ..cache import cached
from ..clock import HOUR, now, seconds
from ..models import DmcReport
from .http import client, get_json

BASE = "https://www.dmc.gov.lk"
REPORTS = BASE + "/images/dmcreports/"
REPORT_TYPES = {"river": 6, "situation": 1, "weather": 2, "landslide": 5}
LISTING = BASE + "/index.php?option=com_dmcreports&view=reports&Itemid=277&report_type_id={}&limit={}&lang=en"
# Each table row holds: title, date, time and a link to the PDF. A few link to a picture instead, and are left out.
ROW = re.compile(
    r'<tr class="rowdate_\d+">\s*<td>([^<]*)</td>\s*<td>([^<]*)</td>\s*<td>([^<]*)</td>(?:(?!</tr>).)*?'
    r'href="(/images/dmcreports/[^"]+?\.pdf)"',
    re.S,
)
COPY = "https://raw.githubusercontent.com/nuuuwan/lk_dmc/data_{0}/data/{0}/"
COPIED = {
    "river": "lk_dmc_river_water_level_and_flood_warnings", "situation": "lk_dmc_situation_reports",
    "weather": "lk_dmc_weather_forecasts", "landslide": "lk_dmc_landslide_warnings",
}
COPY_TOO_OLD = 3 * HOUR  # after this, a new warning may well be missing from it

log = logging.getLogger("uvicorn.error")


class DmcReports:
    """Lists the latest reports and downloads their PDFs."""

    def __init__(self):
        self._copies: dict[str, str] = {}  # where the copy of a report is, by the report's own link
        self._from_copy: dict[str, bool] = {}  # whether each kind was last listed from the copy

    @property
    def delayed(self) -> bool:
        """Whether any list came from the copy, so the newest reports may be missing."""
        return any(self._from_copy.values())

    @cached(seconds=10 * 60)
    def latest(self, kind: str = "river", most: int = 10) -> list[DmcReport]:
        """The newest reports of one kind (river, situation, weather or landslide)."""
        try:
            reports = self._listed(kind, most)
            self._from_copy[kind] = False
        except (httpx.HTTPError, ValueError) as error:
            log.warning("The DMC's %s reports are read from the copy: %r", kind, error)
            reports = self._copied(kind, most)
            self._from_copy[kind] = True
        return reports

    def pdf(self, url: str) -> bytes:
        """Download a report. Only DMC report links are allowed, so the AI reads nothing else."""
        if not url.startswith(REPORTS):
            raise ValueError("Only DMC report links can be drafted from.")
        return client.get(self._copies.get(url, url)).content

    def _listed(self, kind: str, most: int) -> list[DmcReport]:
        page = client.get(LISTING.format(REPORT_TYPES[kind], most), timeout=15)
        rows = ROW.findall(page.text)
        if not rows:  # these lists are never empty, so this is some other page
            raise ValueError("No reports on the page.")
        return [
            DmcReport(title=title.strip(), kind=kind, published=f"{date} {time}", url=BASE + html.unescape(path))
            for title, date, time, path in rows
        ]

    def _copied(self, kind: str, most: int) -> list[DmcReport]:
        folder = COPY.format(COPIED[kind])
        made = seconds(get_json(folder + "summary.json")["time_updated"], "%Y-%m-%d %H:%M:%S")
        if now() - made > COPY_TOO_OLD:
            raise httpx.HTTPError("The copy of the DMC's reports is too old.")
        rows = csv.DictReader(io.StringIO(client.get(folder + "docs_last100.tsv").text), delimiter="\t")
        reports = []
        for row in rows:
            day, url = row["date_str"], row["url_pdf"]
            if not url.startswith(REPORTS):
                continue
            self._copies[url] = f"{folder}{day[:3]}0s/{day[:4]}/{row['doc_id']}/doc.pdf"
            reports.append(DmcReport(title=row["description"], kind=kind, published=f"{day} {row['time_str']}", url=url))
        return sorted(reports, key=lambda report: report.published, reverse=True)[:most]
