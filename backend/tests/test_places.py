"""A place's level, above all that it never says "No danger now" without checking."""

from types import SimpleNamespace

import httpx
import pytest

from app.hazards import FLOOD
from app.models import Gauge, GaugeStatus
from app.services.places import PlaceService
from app.sources.geocode import Geocoder


def place_status(level: float | None = 1.0, rain_mm: float | None = 0.0, met_checked: bool = True):
    """Mahaoya's status with this river level, rain forecast and Met feed. None: that source is down."""

    def forecast(lat, lon):
        if rain_mm is None:
            raise httpx.ConnectError("refused")
        return rain_mm, rain_mm

    gauge = Gauge(id="g", name="G", basin="Maduru Oya", lat=7.4, lon=81.2, steps=[4, 5, 6])
    nearest = level is not None and (
        GaugeStatus(gauge=gauge, time=0, level=level, severity=FLOOD.assess(level, gauge.steps), rise_per_hour=0), 24.0
    )
    return PlaceService(
        rivers=SimpleNamespace(nearest=lambda lat, lon: nearest or None),
        weather=SimpleNamespace(rain_mm=forecast),
        geocoder=Geocoder(),
        help_finder=None,
        flood_maps=SimpleNamespace(covering=lambda lat, lon: []),
        flood_model=SimpleNamespace(depth_class=lambda lat, lon: 0),
        met=SimpleNamespace(in_force=lambda: [], up_to_date=lambda: met_checked),
        warnings=SimpleNamespace(active=lambda district: []),
        hazard=FLOOD,
    ).status(7.531, 81.357)


def test_no_danger_needs_the_river_and_the_rain_to_be_checked():
    assert place_status().headline == "No danger now"


@pytest.mark.parametrize("down, headline", [
    ({"rain_mm": None}, "We can't check the rain right now"),
    ({"met_checked": False}, "We can't check the rain right now"),
    ({"level": None}, "We can't check the river right now"),
    ({"level": None, "rain_mm": None}, "We can't check the river or the rain right now"),
])
def test_missing_data_is_said_instead_of_no_danger(down, headline):
    status = place_status(**down)
    assert status.headline == headline
    assert status.severity.key == "not_checked"
    assert "right now" in status.reasons[0]


def test_a_known_danger_is_shown_even_when_other_data_is_missing():
    status = place_status(level=4.5, rain_mm=None)
    assert status.headline == "Be ready"
    assert status.reasons[0] == "We can't get the rain forecast right now."


def test_heavy_rain_where_water_never_reached_is_be_ready_but_very_heavy_rain_is_danger():
    assert place_status(rain_mm=120).headline == "Be ready"
    assert place_status(rain_mm=160).headline == "Danger: move to safety"
