"""The flood model grid saved in app/data, and how places use it next to official flood maps."""

from app.models import FloodArea
from app.services.places import _reasons
from app.sources.flood_model import FloodModel

HANWELLA = (6.9097, 80.0831)  # a gauge on the Kelani Ganga's flood plain
SEA = (6.5, 79.7)


def test_the_model_floods_river_plains_but_not_the_sea():
    model = FloodModel()
    assert model.depth_class(*HANWELLA) > 0
    assert model.depth_class(*SEA) == 0


def test_the_picture_around_a_point_contains_it():
    picture = FloodModel().around(*HANWELLA)
    assert picture.south < HANWELLA[0] < picture.north
    assert picture.west < HANWELLA[1] < picture.east
    assert picture.image.startswith("data:image/png;base64,")


def test_official_maps_come_before_the_model():
    past = [
        FloodArea(basin="Kelani Ganga", year=year, name=f"Kelani Ganga flood {year}", geometry={})
        for year in (2016, 1989)
    ]
    [with_map] = _reasons(None, [], None, past, modelled_depth=2)
    [without_map] = _reasons(None, [], None, [], modelled_depth=2)
    assert str(with_map) == "Water from the Kelani Ganga reached this spot in 1989, 2016."
    assert "1 to 3 metres" in str(without_map)
