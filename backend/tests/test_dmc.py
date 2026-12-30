"""The DMC's list of reports, and the public copy of it for when the DMC's site can't be reached."""

from datetime import datetime

import httpx
import pytest

from app.clock import HOUR, SRI_LANKA_TIME, now
from app.sources import dmc
from app.sources.dmc import DmcReports
from app.sources.http import SourceClient

LINK = "https://www.dmc.gov.lk/images/dmcreports/Landslide_1.pdf"
ROWS = f"""doc_id\tdate_str\tdescription\turl_pdf\ttime_str
2026-12-25-12-00-old\t2026-12-25\tOlder\t{LINK}0\t12:00
2026-12-26-12-00-new\t2026-12-26\tLandslide Warning\t{LINK}\t12:00
2026-12-27-12-00-odd\t2026-12-27\tElsewhere\thttps://example.org/a.pdf\t12:00
"""
PAGE = """<tr class="rowdate_1"><td>From the DMC</td><td>2026-12-28</td><td>12:00</td>
<td><a href="/images/dmcreports/A.pdf"></a></td></tr>"""


def use(monkeypatch, site: httpx.Response | Exception, hours_old: float = 1) -> list[str]:
    """Stands in for the DMC's site and the copy. Returns the addresses asked for, as they come."""
    asked = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(str(request.url))
        if request.url.host == "www.dmc.gov.lk":
            if isinstance(site, Exception):
                raise site
            return site
        if request.url.path.endswith("summary.json"):
            made = datetime.fromtimestamp(now() - hours_old * HOUR, SRI_LANKA_TIME)
            return httpx.Response(200, json={"time_updated": f"{made:%Y-%m-%d %H:%M:%S}"})
        return httpx.Response(200, text=ROWS)

    client = SourceClient(transport=httpx.MockTransport(answer))
    monkeypatch.setattr(dmc, "client", client)
    monkeypatch.setattr(dmc, "get_json", lambda url: client.get(url).json())
    return asked


def test_the_dmc_site_comes_first(monkeypatch):
    use(monkeypatch, httpx.Response(200, text=PAGE))
    reports = DmcReports()
    assert [found.title for found in reports.latest("landslide")] == ["From the DMC"]
    assert not reports.delayed


@pytest.mark.parametrize("site", [httpx.ConnectTimeout("no answer"), httpx.Response(403), httpx.Response(200, text="Blocked")])
def test_the_copy_is_read_when_the_site_cannot_be(monkeypatch, site):
    asked = use(monkeypatch, site)
    reports = DmcReports()
    assert [(found.title, found.url) for found in reports.latest("landslide")] == [("Landslide Warning", LINK), ("Older", LINK + "0")]
    assert reports.delayed
    reports.pdf(LINK)
    assert asked[-1].endswith("/lk_dmc_landslide_warnings/2020s/2026/2026-12-26-12-00-new/doc.pdf")


def test_an_old_copy_is_not_trusted(monkeypatch):
    use(monkeypatch, httpx.Response(403), hours_old=4)
    with pytest.raises(httpx.HTTPError):
        DmcReports().latest("landslide")


def test_only_dmc_reports_are_downloaded():
    with pytest.raises(ValueError):
        DmcReports().pdf("https://example.org/a.pdf")
