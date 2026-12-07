"""Reading the Department of Meteorology's CAP feed, and how its warnings set a place's rain level."""

from types import SimpleNamespace

import pytest

from app.hazards import FLOOD
from app.services.places import _reasons
from app.sources import met_warnings
from app.sources.ds_divisions import DsDivisions
from app.sources.met_warnings import MetWarnings, covering

# Trimmed copies of a real list (one per language) and of the warning's own English file.
LIST = """<rss version="2.0"><channel><item>
  <title>Amber Warning (Be Prepared) - Heavy Rain (Today) {language}</title>
  <link>https://was.meteo.gov.lk/cap/{language}/8b6c23c4.xml</link>
  <category>Heavy Rain</category>
  <description>Rain likely ({language}). Status: Active. Valid until: 07 December 2026, 11:00 AM.</description>
</item></channel></rss>"""

# The square outline covers 7.0-8.0 N, 81.0-82.0 E.
CAP = """<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><info>
  <onset>2026-12-06T11:00:00+05:30</onset>
  <expires>2026-12-07T11:00:00+05:30</expires>
  <area>
    <areaDesc>Districts: Ampara, Nuwaraeliya
Divisional Secretariats: Hambantota, Padaw Iya, Nowhere</areaDesc>
    <polygon>7.0,81.0 7.0,82.0 8.0,82.0 8.0,81.0 7.0,81.0</polygon>
  </area>
</info></alert>"""


@pytest.fixture
def met(monkeypatch) -> MetWarnings:
    """The feed reader, answered from the copies above instead of the internet."""
    def fake_get(url: str) -> SimpleNamespace:
        return SimpleNamespace(text=LIST.format(language=url.split("/")[-2]) if url.endswith("rss.xml") else CAP)
    monkeypatch.setattr(met_warnings.client, "get", fake_get)
    return MetWarnings(DsDivisions())


def test_a_warning_is_read_in_all_three_languages(met):
    [warning] = met.current()
    assert (warning.id, warning.level, warning.rank) == ("8b6c23c4", "amber", 2)
    assert warning.label == "Amber Warning (Be Prepared)"
    assert warning.event == "Heavy Rain"
    assert warning.headline["ta"].endswith("ta")
    assert warning.description["si"] == "Rain likely (si)."  # without the status and end time
    assert warning.until - warning.starts == 24 * 3600
    assert warning.districts == ["Ampara", "Nuwaraeliya"]
    assert warning.divisions == ["Hambantota", "Padaw Iya", "Nowhere"]
    assert warning.unplaced == ["Nowhere"]
    assert warning.geometry["coordinates"][0][0][1] == [82.0, 7.0]  # GeoJSON order: [lon, lat]


def test_a_place_is_covered_inside_the_outline_or_in_a_named_district_or_ds_division(met):
    warnings = met.current()
    assert covering(warnings, 7.5, 81.5, district=None)
    assert covering(warnings, 6.97, 80.78, district="Nuwara Eliya")  # outside the outline, but its district is named
    assert covering(warnings, 6.124, 81.12, district=None)  # Hambantota town, in a named DS division
    assert not covering(warnings, 6.93, 79.85, district="Colombo")


def test_the_met_level_sets_the_rain_level_instead_of_the_forecast(met):
    [warning] = met.current()
    assert FLOOD.sets_rain(warning)
    assert FLOOD.assess_met([warning]).label == "Heavy rain"
    [reason] = _reasons([], [warning], None, [], 0)
    assert str(reason) == "Department of Meteorology warning here: Amber Warning (Be Prepared), Heavy Rain."
