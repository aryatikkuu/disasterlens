"""Finding the nearest help from the saved OpenStreetMap list."""

from app.models import HelpPlace
from app.sources import help
from app.sources.help import KINDS, OpenStreetMap

KANDY = (7.2931, 80.6350)


def place(kind: str, name: str, lat: float, lon: float) -> HelpPlace:
    return HelpPlace(kind=kind, name=name, lat=lat, lon=lon, distance_km=0)


def test_the_nearest_places_within_10_km_come_first(monkeypatch):
    saved = [
        place("Police", "Far", 7.6, 80.6),  # about 34 km away
        place("Hospital", "Next door", 7.2935, 80.6350),
        place("Fire station", "Across town", 7.31, 80.62),
    ]
    monkeypatch.setattr(help, "_saved", lambda: saved)
    found = OpenStreetMap().near(*KANDY)
    assert [p.name for p in found] == ["Next door", "Across town"]
    assert found[0].distance_km < found[1].distance_km
    assert saved[1].distance_km == 0  # the saved list is not changed, so requests never mix


def test_only_the_two_nearest_of_each_kind_are_given(monkeypatch):
    hospitals = [place("Hospital", f"H{i}", 7.293 + i / 1000, 80.635) for i in range(1, 5)]
    monkeypatch.setattr(help, "_saved", lambda: [*hospitals, place("Police", "P", 7.31, 80.62)])
    assert [p.name for p in OpenStreetMap().near(*KANDY)] == ["H1", "H2", "P"]


def test_the_saved_list_covers_every_kind_of_help():
    assert {p.kind for p in help._saved()} == set(KINDS.values())
    assert OpenStreetMap().near(*KANDY)  # Kandy town has help within 10 km
