"""Distances on the map."""

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371


def km_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance between two points, in kilometres (haversine formula)."""
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return round(2 * EARTH_RADIUS_KM * asin(sqrt(a)), 1)
