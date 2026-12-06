"""Points inside flood areas, and tidy names for the official flood maps."""

from app.geo import inside
from app.sources.flood_maps import _name

# A 4 x 4 square with a 2 x 2 hole in the middle, as GeoJSON [lon, lat] rings.
SQUARE = [[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]]
HOLE = [[1, 1], [3, 1], [3, 3], [1, 3], [1, 1]]


def test_a_point_in_the_square_but_not_the_hole_is_inside():
    polygon = {"type": "Polygon", "coordinates": [SQUARE, HOLE]}
    assert inside(lat=0.5, lon=0.5, geometry=polygon)
    assert not inside(lat=2, lon=2, geometry=polygon)
    assert not inside(lat=5, lon=5, geometry=polygon)


def test_any_part_of_a_multipolygon_counts():
    far_square = [[lon + 10, lat] for lon, lat in SQUARE]
    shapes = {"type": "MultiPolygon", "coordinates": [[SQUARE], [far_square]]}
    assert inside(lat=2, lon=12, geometry=shapes)


def test_flood_names_use_our_river_spelling():
    assert _name("Kelani Ganga", "Kelani Ganag Flood 2016 Major") == "Kelani Ganga flood 2016 (major)"
    assert _name("Maha Oya", "Maha Oya (102) Flood 2016") == "Maha Oya flood 2016"
