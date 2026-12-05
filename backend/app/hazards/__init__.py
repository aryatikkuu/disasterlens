"""Hazard profiles: one per disaster type. Floods first; landslides can be added the same way."""

from .flood import FLOOD
from .profile import UNKNOWN, HazardProfile

PROFILES = {FLOOD.key: FLOOD}

__all__ = ["FLOOD", "PROFILES", "UNKNOWN", "HazardProfile"]
