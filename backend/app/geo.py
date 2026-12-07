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


def middle(geometry: dict) -> tuple[float, float]:
    """The middle (lat, lon) of a GeoJSON shape's biggest polygon: its centre of area."""
    ring = max((polygon[0] for polygon in polygons(geometry)), key=len)
    parts = [  # a thin triangle from the first corner to each edge: its size, and its own middle
        ((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0), (x0 + x1 + x2) / 3, (y0 + y1 + y2) / 3)
        for (x0, y0) in ring[:1]
        for (x1, y1), (x2, y2) in zip(ring, ring[1:])
    ]
    size = sum(part for part, _, _ in parts)
    return sum(part * y for part, _, y in parts) / size, sum(part * x for part, x, _ in parts) / size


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
