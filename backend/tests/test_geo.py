"""Points inside flood areas, and tidy names for the official flood maps."""

from app.geo import inside
from app.sources.flood_maps import _year_and_name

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


def test_overlapping_polygons_do_not_cancel_out():
    shapes = {"type": "MultiPolygon", "coordinates": [[SQUARE], [SQUARE]]}
    assert inside(lat=0.5, lon=0.5, geometry=shapes)


def test_flood_names_use_our_river_spelling():
    kelani = _year_and_name("Kelani Ganga", {"Flooding_area": "Kelani Ganag Flood 2016 Major"})
    assert kelani == {"year": 2016, "name": "Kelani Ganga flood 2016 (major)"}
    assert _year_and_name("Maha Oya", {"Flooding_area": "Maha Oya (102) Flood 2016"})["name"] == "Maha Oya flood 2016"
