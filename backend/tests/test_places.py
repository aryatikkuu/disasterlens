"""A place's level, above all that it never says there is no danger without checking."""

from types import SimpleNamespace

import httpx
import pytest

from app.clock import now
from app.hazards import FLOOD, UNKNOWN
from app.models import Gauge, GaugeStatus, OfficialWarning, RiverOutlook, WarningBoard, phrase
from app.services.outlook import POSSIBLE
from app.services.places import PlaceService
from app.sources.geocode import Geocoder


def place_status(
    level: float | None = 1.0, rain_mm: float | None = 0.0, met_checked: bool = True,
    km: float = 24.0, steps: tuple | None = (4, 5, 6), hours: int = 1, next_level: float | None = None,
    official: tuple = (), depth: int = 0,
):
    """Mahaoya's status with this river level, rain forecast and Met feed (None: that source is
    down), when the nearest gauge is this far away, has these warning levels and reported this many
    hours ago. `next_level` adds a second gauge that has just reported. `official` has official warnings there, as
    (kind, rank, hours left), and `depth` is how deep the flood model says water could be."""

    def forecast(lat, lon):
        if rain_mm is None:
            raise httpx.ConnectError("refused")
        return rain_mm, rain_mm

    def gauge(name: str, level: float, km: float, hours: int = 1) -> tuple[GaugeStatus, float]:
        return GaugeStatus(
            gauge=Gauge(id=name, name=name, basin="Maduru Oya", lat=7.4, lon=81.2, steps=steps),
            time=now() - hours * 3600, level=level, severity=FLOOD.assess(level, steps) if hours <= 48 else UNKNOWN,
            rise_per_hour=0, fresh=hours <= 6,
        ), km

    gauges = [] if level is None else [gauge("G", level, km, hours)]
    if next_level is not None:
        gauges.append(gauge("H", next_level, 30.0))
    return PlaceService(
        rivers=SimpleNamespace(near=lambda lat, lon: gauges),
        outlook=SimpleNamespace(at=lambda gauge: RiverOutlook(
            gauge=gauge, level=1, rain_mm=0, chance=POSSIBLE, text=phrase("It could rise.")
        )),
        flood_risk=SimpleNamespace(at=lambda lat, lon, level: None),
        weather=SimpleNamespace(rain_mm=forecast),
        geocoder=Geocoder(),
        help_finder=None,
        flood_maps=SimpleNamespace(covering=lambda lat, lon: []),
        flood_model=SimpleNamespace(depth_class=lambda lat, lon: depth),
        met=SimpleNamespace(in_force=lambda: [], up_to_date=lambda: met_checked),
        official=SimpleNamespace(at=lambda lat, lon: [
            OfficialWarning(kind=kind, rank=rank, starts=0, until=now() + left * 3600, url="u")
            for kind, rank, left in official
        ], current=lambda: WarningBoard(id="latest", time=0)),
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
    ({"hours": 10}, "We can't check the river right now"),
    ({"hours": 60}, "We can't check the river right now"),
    ({"hours": 10, "next_level": 1.0}, "We can't check the river right now"),
])
def test_missing_data_is_said_instead_of_no_danger(down, headline):
    status = place_status(**down)
    assert status.headline == headline
    assert status.severity.key == "unknown"


def test_everything_missing_is_listed():
    assert reasons(level=None, rain_mm=None) == [
        "We can't get the rain forecast right now.", "We have no river readings right now."
    ]


def test_a_far_gauge_or_one_without_levels_is_explained_once():
    assert reasons(km=123.0)[:2] == [
        "There is no river gauge within 40 km.",
        "The river gauge G on the Maduru Oya (123 km away) is at Normal level and not changing.",
    ]
    assert reasons(steps=None) == [
        "The river gauge G on the Maduru Oya (24 km away) has no warning levels set.",
        "No heavy rain is expected in the next day.",
    ]


def test_a_known_danger_is_shown_even_when_other_data_is_missing():
    assert place_status(level=4.5, km=60.0).headline == "Be ready"  # a far gauge can still warn, such as from upstream
    assert place_status(level=4.5, rain_mm=None).headline == "Be ready"
    assert reasons(level=4.5, rain_mm=None)[0] == "We can't get the rain forecast right now."


def test_a_silent_gauge_still_warns_but_never_says_there_is_no_danger():
    assert place_status(level=6.5, hours=10).headline == "Danger: move to safety"  # high when last heard from
    assert place_status(level=6.5, hours=60).headline == "We can't check the river right now"  # too long ago to know
    assert place_status(hours=10, next_level=4.5).headline == "Be ready"  # the next gauge is high
    assert reasons(hours=10, next_level=1.0)[:2] == [
        "The river gauge G on the Maduru Oya (24 km away) last reported 10 hours ago, at Normal level.",
        "The river gauge H on the Maduru Oya (30 km away) is at Normal level and not changing.",
    ]
    assert reasons(hours=60)[0] == "The river gauge G on the Maduru Oya (24 km away) has not reported for 2 days."


def test_the_outlook_is_for_the_nearest_gauge_that_reports():
    assert place_status().outlook.gauge.id == "G"
    assert place_status(hours=10, next_level=1.0).outlook.gauge.id == "H"
    assert place_status(hours=10).outlook is None
    assert place_status(km=60.0).outlook is None  # too far away to say anything about this place


def test_the_outlook_never_changes_the_level():
    assert place_status().headline == "No flood danger now"
    assert place_status().outlook.chance == POSSIBLE


def test_heavy_rain_where_water_never_reached_is_be_ready_but_very_heavy_rain_is_danger():
    assert place_status(rain_mm=120).headline == "Be ready"
    assert place_status(rain_mm=160).headline == "Danger: move to safety"


def test_a_landslide_warning_is_never_under_a_green_sign():
    status = place_status(official=[("landslide", 3, 5)])
    assert (status.headline, status.severity.label) == ("Leave steep slopes now", "Landslide warning: Red")
    assert str(status.reasons[0]).startswith("Official landslide warning: Red, until ")
    assert place_status(official=[("landslide", 1, 5)], rain_mm=None).headline == "Watch for landslides"


def test_the_worse_danger_comes_first_with_a_step_for_the_other():
    flood = place_status(level=6.5, official=[("landslide", 3, 5)])  # equal, so the flood
    assert flood.headline == "Danger: move to safety"
    assert flood.advice[-1] == "If you live on or below a steep slope, leave now."
    landslide = place_status(level=4.5, official=[("landslide", 2, 5)])
    assert landslide.headline == "Get ready to leave steep slopes"
    assert landslide.advice.count("Pack papers, medicines, water and a torch.") == 1  # both dangers ask for it


def test_after_a_landslide_warning_ends_people_are_told_to_check():
    status = place_status(official=[("landslide", 3, -2)])
    assert (status.headline, status.severity.key) == ("Landslides: call 117 to check", "unknown")
    assert place_status(level=4.5, official=[("landslide", 3, -2)]).headline == "Be ready"


@pytest.mark.parametrize("rank, depth, headline", [
    (3, 2, "Danger: move to safety"), (3, 0, "Get ready to leave"), (2, 0, "Be ready"), (1, 0, "Be ready"),
])
def test_an_official_flood_warning_counts_in_full_where_water_could_reach(rank, depth, headline):
    assert place_status(official=[("flood", rank, 5)], depth=depth).headline == headline


def test_a_storm_at_sea_does_not_change_the_flood_level():
    assert place_status(official=[("storm", 3, 5)]).headline == "No flood danger now"
