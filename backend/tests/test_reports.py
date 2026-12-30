"""Reading official warnings out of the reports on the DMC's site, above all never guessing."""

import pytest

from app.clock import HOUR, local_time
from app.models import DmcReport
from app.sources.dmc import ROW
from app.sources.ds_divisions import DsDivisions
from app.sources.pdf import Piece
from app.sources.reports import FloodReader, LandslideReader, StormReader
from app.sources.reports import floods, landslides, storms


def report(title: str = "Flood Warning", url: str = "u") -> DmcReport:
    return DmcReport(title=title, kind="river", published="2026-12-08 12:00", url=url)


# --- landslides ---

VALID = "Validity Period :  From 12:00 hrs on 07.12.2026 To 12:00 hrs on 08.12.2026"
ENDING = ("Divisional Secretariat", "Di vision(s) (DSD) and", "surrounding areas.")  # with a stray space, as they have


def table(*rows: tuple[str, str, str, str], note: str = "Note: shifted one level up") -> list[Piece]:
    """A landslide table, with its headers in the middle of their columns. Empty cells have no words at all."""
    pieces = [Piece(0, 0, across, text) for across, text in (
        (40, "District"), (150, "Level 1 (Yellow)"), (290, "Level 2 (Amber)"), (430, "Level 3 (Red)")
    )]
    for number, (district, *cells) in enumerate(rows, 1):
        pieces.append(Piece(0, number * 100, 30, district))
        for left, cell in zip((110, 250, 390), cells):
            lines = [*cell.split("\n"), *ENDING] if cell else []
            pieces += [Piece(0, number * 100 + down, left, line) for down, line in enumerate(lines)]
    return sorted([*pieces, Piece(0, 9000, 30, note)])


def read_landslides(monkeypatch, pieces: list[Piece], text: str = VALID):
    monkeypatch.setattr(landslides, "text_of", lambda pdf: text)
    monkeypatch.setattr(landslides, "pieces_of", lambda pdf: pieces)
    return LandslideReader(DsDivisions()).read(report("Landslide EW Report"), b"")


def test_a_landslide_table_is_read_by_its_columns(monkeypatch):
    warning = read_landslides(monkeypatch, table(
        ("Kandy", "* Deltota,\nHarispattuwa", "", "↑ Panvila,\n↑↑ Medadumbara and\n* Poojapitiya"),
        ("Matale", "", "↑ Laggala Pallegama", "Rattota"),
    ))
    assert warning.areas == {
        "Deltota": 1, "Harispattuwa": 1, "Laggala": 2, "Panvila": 3, "Medadumbara": 3, "Poojapitiya": 3, "Rattota": 3,
    }
    assert (warning.rank, warning.unplaced) == (3, [])
    assert (local_time(warning.starts), local_time(warning.until)) == ("7/12, 12:00", "8/12, 12:00")


def test_a_full_stop_after_hrs_is_read_too(monkeypatch):
    warning = read_landslides(monkeypatch, table(("Kandy", "Deltota", "", "")), VALID.replace("hrs", "hrs."))
    assert (local_time(warning.starts), local_time(warning.until)) == ("7/12, 12:00", "8/12, 12:00")


def test_a_division_newer_than_the_map_warns_the_ones_it_was_made_from(monkeypatch):
    warning = read_landslides(monkeypatch, table(
        ("Nuwara Eliya", "Hanguranketha and\nKotmale East", "", "Mathurata and\nNi ldandahinna")
    ))
    assert warning.areas == {"Hanguranketa": 3, "Walapane": 3, "Kothmale": 1}  # the worst of each


def test_names_not_on_the_map_are_listed(monkeypatch):
    assert read_landslides(monkeypatch, table(("Kandy", "Deltota and\nNowhere", "", ""))).unplaced == ["Nowhere"]


@pytest.mark.parametrize("pieces, text", [
    (table(("Kandy", "Deltota", "", "")), "a scan has no words"),
    ([], VALID),
    (table(("Kandy", "Nowhere", "", "")), VALID),
    (table(("Kandy", "Deltota", "", ""), note="Something else"), VALID),
    (table(("Kandy", "Deltota Divisions of", "", "")), VALID),
])
def test_a_landslide_report_that_has_changed_is_not_guessed_at(monkeypatch, pieces, text):
    with pytest.raises(ValueError):
        read_landslides(monkeypatch, pieces, text)


# --- floods ---

FLOOD = """Valid till 11.45 a.m. on 10th of December 2026
Flood Warning Message   : Number 02  Colour – Red
දැදුරු ඔය - Deduru Oya Basin
It applies to the Divisional Secretariat Divisions of Wariyapola, Mahawa and
Chilaw. The flood warning is extended."""
OTHER_FLOOD = """Valid till 3.30 PM on 08th of December 2026
Flood Warning Message   : Number - 01   Colour – Amber
Amban Ganga Sub basin in Mahaweli River Basin
in low-lying areas, falling within the Elahera, Thamankaduwa and Dimbulagala Divisional Secretariat Divisions, during"""


def read_flood(monkeypatch, text: str):
    monkeypatch.setattr(floods, "text_of", lambda pdf: text)
    return FloodReader(DsDivisions()).read(report(), b"")


def test_flood_warnings_are_read_in_both_wordings(monkeypatch):
    warning = read_flood(monkeypatch, FLOOD)
    assert (warning.river, local_time(warning.until)) == ("Deduru Oya", "10/12, 11:45")
    assert warning.areas == {"Wariyapola": 3, "Maho": 3, "Chilaw": 3}  # Mahawa is Maho, not Mahawewa
    other = read_flood(monkeypatch, OTHER_FLOOD)
    assert (other.river, local_time(other.until)) == ("Amban Ganga", "8/12, 15:30")
    assert other.areas == {"Elahera": 2, "Thamankaduwa": 2, "Dimbulagala": 2}


def test_a_river_is_named_as_its_gauges_are(monkeypatch):
    assert read_flood(monkeypatch, FLOOD.replace("Deduru Oya Basin", "Nilwala River Basin")).river == "Nilwala Ganga"


def test_a_flood_warning_that_seems_to_end_before_it_starts_lasts_as_long_as_they_do(monkeypatch):
    warning = read_flood(monkeypatch, FLOOD.replace("December", "September"))  # a real mistake
    assert warning.until - warning.starts == 48 * HOUR


@pytest.mark.parametrize("missing", ["Colour – Red", "Valid till", "Divisional"])
def test_a_flood_report_without_its_main_parts_is_not_guessed_at(monkeypatch, missing):
    with pytest.raises(ValueError):
        read_flood(monkeypatch, FLOOD.replace(missing, ""))


EXTENSION = """Valid till 3.00 PM on 10th of December 2026
Flood Warning Message   : Number - 02   Colour – Amber
Mundeni Aru Basin
The flood warning issued for the Mundeni Aru Basin is hereby extended for a
further 48 hours."""


def test_a_flood_warning_that_only_extends_another_says_when_that_one_ends(monkeypatch):
    warning = read_flood(monkeypatch, EXTENSION.replace("Mundeni Aru", "Kala Oya"))
    assert (warning.river, warning.rank, warning.areas) == ("Kala Oya", 2, {})
    assert (local_time(warning.extends), local_time(warning.until)) == ("8/12, 15:00", "10/12, 15:00")


def test_the_areas_of_an_extended_warning_the_dmc_never_posted_are_known(monkeypatch):
    warning = read_flood(monkeypatch, EXTENSION)
    assert (warning.areas, warning.extends) == ({"Mahaoya": 2, "Eravur Pattu": 2, "Koralai Pattu": 2}, 0)


def test_areas_worded_in_a_new_way_are_not_taken_from_an_earlier_warning(monkeypatch):
    with pytest.raises(ValueError):
        read_flood(monkeypatch, EXTENSION + " Now also for Divisional Secretariat areas nearby.")


def test_flood_warnings_are_found_by_their_title_or_their_link():
    reader = FloodReader(DsDivisions())
    assert reader.reads(report("Flood Warning Deduru Oya - RED Alert"))
    assert reader.reads(report("water level", "/Deduru_Oya_Flood_Warning_-_NO_01.pdf"))
    assert not reader.reads(report("Water level & Rainfall"))


WITHDRAWAL = """Flood Warnings Withdrawn for the Following River Basins:
1. Kala Oya
2. Mahaweli River
The Hydrology and Disaster Management Division continues to monitor"""


def test_a_withdrawal_names_its_rivers_as_their_warnings_do(monkeypatch):
    reader = FloodReader(DsDivisions())
    assert reader.withdraws(report("Withdrawal - Flood Warning for Mahaweli River"))
    assert not reader.withdraws(report())
    monkeypatch.setattr(floods, "text_of", lambda pdf: WITHDRAWAL)
    assert reader.withdrawn(b"") == ["Kala Oya", "Mahaweli Ganga"]
    monkeypatch.setattr(floods, "text_of", lambda pdf: "a scan has no words")
    with pytest.raises(ValueError):
        reader.withdrawn(b"")


# --- storms ---

STORM = """වලංගු Warning for the Deep depression
Issued at
08 December 2026
10.30 am
Valid From
08 December 2026
10.30 am
Valid Until
09 December 2026
04:00 pm
Bulletin No
TCA/26/12/08/01-EN

  Take Action!
It lay about 310km southeast of
Hambantota.
The wind speed in the sea areas marked above the “Warning” category on the map below
 www.meteo.gov.lk
2026-12-08 05.30 a.m. 3.5/82.2 Deep Depression
2026-12-09 05.30 p.m. 1.7/79.1 Cyclonic Storm
Sea Areas Around the Island
These sea areas may be very rough.
Next bulletin will be issued at 10.30 a.m."""


def read_storm(monkeypatch, text: str):
    monkeypatch.setattr(storms, "text_of", lambda pdf: text)
    return StormReader().read(report(), b"")


def test_a_storm_bulletin_gives_its_level_words_and_path(monkeypatch):
    storm = read_storm(monkeypatch, STORM)
    assert (storm.rank, local_time(storm.starts), local_time(storm.until)) == (3, "8/12, 10:30", "9/12, 16:00")
    assert storm.text == "It lay about 310km southeast of Hambantota. These sea areas may be very rough."
    assert [(local_time(point.time), point.lat, point.lon) for point in storm.path] == [
        ("8/12, 05:30", 3.5, 82.2), ("9/12, 17:30", 1.7, 79.1)
    ]


def test_a_low_pressure_area_is_amber_and_has_no_path(monkeypatch):
    storm = read_storm(monkeypatch, STORM.replace("Take Action!", "PLEASE BE PREPARED!").replace("3.5/82.2", "").replace("1.7/79.1", ""))
    assert (storm.rank, storm.path) == (2, [])
    with pytest.raises(ValueError):
        read_storm(monkeypatch, STORM.replace("Take Action!", ""))


def test_storm_bulletins_are_found_by_their_title():
    for title in ("Warning for the Deep depression in the Bay- Red", "Advisory for the low-pressure area", "Cyclone Kani"):
        assert StormReader().reads(report(title))
    assert not StormReader().reads(report("Weather Report"))


# --- the DMC's list ---

def test_a_report_that_is_a_picture_does_not_lend_its_title_to_the_next():
    row = '<tr class="rowdate_1"><td>{0}</td><td>2026-12-08</td><td>12:00</td><td><a href="/images/dmcreports/{0}">x</a></td></tr>'
    found = ROW.findall(row.format("a.jpg") + row.format("b.pdf"))
    assert [title for title, *_ in found] == ["b.pdf"]
