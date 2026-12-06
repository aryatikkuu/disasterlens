"""A place's level, above all that it never says there is no danger without checking."""

from types import SimpleNamespace

import httpx
import pytest

from app.hazards import FLOOD
from app.models import Gauge, GaugeStatus
from app.services.places import PlaceService
from app.sources.geocode import Geocoder


def place_status(
    level: float | None = 1.0, rain_mm: float | None = 0.0, met_checked: bool = True,
    km: float = 24.0, steps: tuple | None = (4, 5, 6),
):
    """Mahaoya's status with this river level, rain forecast and Met feed (None: that source is
    down), when the nearest gauge is this far away and has these warning levels."""

    def forecast(lat, lon):
        if rain_mm is None:
            raise httpx.ConnectError("refused")
        return rain_mm, rain_mm

    gauge = Gauge(id="g", name="G", basin="Maduru Oya", lat=7.4, lon=81.2, steps=steps)
    nearest = level is not None and (
        GaugeStatus(gauge=gauge, time=0, level=level, severity=FLOOD.assess(level, gauge.steps), rise_per_hour=0), km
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


def reasons(**case) -> list[str]:
    return [str(reason) for reason in place_status(**case).reasons]


def test_no_danger_needs_the_river_and_the_rain_to_be_checked():
    assert place_status().headline == "No flood danger now"


@pytest.mark.parametrize("down, headline", [
    ({"rain_mm": None}, "We can't check the rain right now"),
    ({"met_checked": False}, "We can't check the rain right now"),
    ({"level": None}, "We can't check the river right now"),
    ({"level": None, "rain_mm": None}, "We can't check the rain right now"),
    ({"km": 123.0}, "No river gauge near here"),
    ({"steps": None}, "We can't check the river here"),
])
def test_missing_data_is_said_instead_of_no_danger(down, headline):
    status = place_status(**down)
    assert status.headline == headline
    assert status.severity.key == "not_checked"


def test_everything_missing_is_listed():
    assert reasons(level=None, rain_mm=None) == [
        "We can't get the rain forecast right now.", "We have no river readings right now."
    ]


def test_a_far_gauge_or_one_without_levels_is_explained_once():
    assert reasons(km=123.0)[:2] == [
        "There is no river gauge within 40 km.",
        "The nearest river gauge, G on the Maduru Oya (123 km away), is at Normal level and not changing.",
    ]
    assert reasons(steps=None) == [
        "The nearest river gauge, G on the Maduru Oya (24 km away), has no warning levels set.",
        "No heavy rain is expected in the next day.",
    ]


def test_a_known_danger_is_shown_even_when_other_data_is_missing():
    assert place_status(level=4.5, km=60.0).headline == "Be ready"  # a far gauge can still warn, such as from upstream
    assert place_status(level=4.5, rain_mm=None).headline == "Be ready"
    assert reasons(level=4.5, rain_mm=None)[0] == "We can't get the rain forecast right now."


def test_heavy_rain_where_water_never_reached_is_be_ready_but_very_heavy_rain_is_danger():
    assert place_status(rain_mm=120).headline == "Be ready"
    assert place_status(rain_mm=160).headline == "Danger: move to safety"
