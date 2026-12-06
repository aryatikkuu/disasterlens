"""Reading the Department of Meteorology's CAP feed, and how its warnings set a place's rain level."""

import pytest

from app.hazards import FLOOD
from app.services.places import _reasons
from app.sources import met_warnings
from app.sources.met_warnings import MetWarnings

FEED = """<rss version="2.0"><channel>
  <item><link>https://was.meteo.gov.lk/cap/en/8b6c23c4.xml</link></item>
</channel></rss>"""

# A trimmed copy of a real warning. The square outline covers 7.0-8.0 N, 81.0-82.0 E.
CAP = """<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><info>
  <event>Heavy Rain</event>
  <onset>2026-12-06T11:00:00+05:30</onset>
  <expires>2026-12-07T11:00:00+05:30</expires>
  <headline>Heavy Rain Amber Warning (Be Prepared) {language}</headline>
  <description>Warning Description: Heavy falls about 100 mm are likely. {language}</description>
  <area>
    <areaDesc>Districts: Ampara, Nuwaraeliya
Divisional Secretariats: Hambantota, Padaw Iya</areaDesc>
    <polygon>7.0,81.0 7.0,82.0 8.0,82.0 8.0,81.0 7.0,81.0</polygon>
  </area>
</info></alert>"""


@pytest.fixture
def met(monkeypatch) -> MetWarnings:
    """The feed reader, answered from the copies above instead of the internet."""
    def fake_get(url: str) -> str:
        return FEED if url.endswith("rss.xml") else CAP.format(language=url.split("/")[-2])
    monkeypatch.setattr(met_warnings, "_get", fake_get)
    return MetWarnings()


def test_a_warning_is_read_in_all_three_languages(met):
    [warning] = met.current()
    assert (warning.id, warning.level, warning.rank) == ("8b6c23c4", "amber", 2)
    assert warning.label == "Amber Warning (Be Prepared)"
    assert warning.headline["ta"].endswith("ta")
    assert warning.description["si"] == "Heavy falls about 100 mm are likely. si"  # the label is dropped
    assert warning.districts == ["Ampara", "Nuwaraeliya"]
    assert warning.divisions == ["Hambantota", "Padaw Iya"]
    assert warning.geometry["coordinates"][0][0][1] == [82.0, 7.0]  # GeoJSON order: [lon, lat]


def test_a_place_is_covered_inside_the_outline_or_in_a_named_district(met):
    assert met.covering(7.5, 81.5, district=None)
    assert met.covering(6.97, 80.78, district="Nuwara Eliya")  # outside the outline, but named
    assert not met.covering(6.93, 79.85, district="Colombo")


def test_the_met_level_sets_the_rain_level_instead_of_the_forecast(met):
    [warning] = met.current()
    assert FLOOD.sets_rain(warning)
    assert FLOOD.assess_met([warning]).label == "Heavy rain"
    assert _reasons(None, [warning], None, [], 0) == [
        "The Department of Meteorology has an Amber Warning (Be Prepared) for heavy rain here."
    ]
