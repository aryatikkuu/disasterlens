"""Official reports from the Disaster Management Centre (dmc.gov.lk), published as PDFs."""

import html
import re
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from ..cache import cached
from ..models import DmcReport
from .http import client

BASE = "https://www.dmc.gov.lk"
REPORT_TYPES = {"river": 6, "situation": 1, "weather": 2, "landslide": 5}
LISTING = BASE + "/index.php?option=com_dmcreports&view=reports&Itemid=277&report_type_id={}&lang=en"
# Each table row holds: title, date, time and a link to the PDF.
ROW = re.compile(
    r'<tr class="rowdate_\d+">\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>.*?'
    r'href="(/images/dmcreports/[^"]+?\.pdf)"',
    re.S,
)


class DmcReports:
    """Lists the latest reports and downloads their PDFs."""

    @cached(seconds=10 * 60)
    def latest(self, kind: str = "river") -> list[DmcReport]:
        """The 10 newest reports of one kind (river, situation, weather or landslide)."""
        page = client.get(LISTING.format(REPORT_TYPES[kind]))
        page.raise_for_status()
        return [
            DmcReport(title=title.strip(), kind=kind, published=f"{date} {time}", url=BASE + html.unescape(path))
            for title, date, time, path in ROW.findall(page.text)
        ]

    def pdf(self, url: str) -> bytes:
        """Download a report. Only DMC report links are allowed, so the AI reads nothing else."""
        if not url.startswith(BASE + "/images/dmcreports/"):
            raise ValueError("Only DMC report links can be drafted from.")
        response = client.get(url)
        response.raise_for_status()
        return response.content

    def text(self, pdf: bytes) -> str:
        """The words and numbers in a report, or nothing if it is a scanned picture."""
        try:
            return "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages).strip()
        except PyPdfError:
            return ""
