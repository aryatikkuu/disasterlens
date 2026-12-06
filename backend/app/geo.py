"""Distances and areas on the map."""

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371


def km_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance between two points, in kilometres (haversine formula)."""
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return round(2 * EARTH_RADIUS_KM * asin(sqrt(a)), 1)


def polygons(geometry: dict) -> list:
    """The polygons of a GeoJSON Polygon or MultiPolygon, each a list of rings."""
    return geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]


def inside(lat: float, lon: float, geometry: dict) -> bool:
    """Whether a point is inside any polygon of a GeoJSON Polygon or MultiPolygon.

    For each polygon, counts how many edges a line going east from the point crosses: an odd
    count means inside. Holes count as outside, as crossing a hole's edge makes the count even
    again. Polygons are checked one by one, so overlapping ones do not cancel out.
    """
    return any(_crossings(lat, lon, polygon) % 2 == 1 for polygon in polygons(geometry))


def _crossings(lat: float, lon: float, rings: list) -> int:
    return sum(
        (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
        for ring in rings
        for (x1, y1), (x2, y2) in zip(ring, ring[1:])
    )
