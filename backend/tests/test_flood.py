"""The flood rules decide warning levels from real numbers, so they must be exact."""

from app.hazards import FLOOD, NOT_CHECKED, UNKNOWN

STEPS = [5.0, 6.0, 7.5]  # alert, minor flood, major flood


def test_levels_start_exactly_at_each_step():
    assert FLOOD.assess(4.99, STEPS).key == "normal"
    assert FLOOD.assess(5.0, STEPS).key == "alert"
    assert FLOOD.assess(6.0, STEPS).key == "minor"
    assert FLOOD.assess(9.0, STEPS).key == "major"


def test_gauge_without_published_levels_is_unknown():
    assert FLOOD.assess(3.0, None) == UNKNOWN


def test_rain_levels():
    assert FLOOD.assess_rain(20).key == "light"
    assert FLOOD.assess_rain(80).key == "fairly_heavy"
    assert FLOOD.assess_rain(150).key == "very_heavy"


def test_a_place_that_could_not_be_checked_never_sounds_safe():
    assert FLOOD.headline_for(NOT_CHECKED, ["river", "rain"]) == "We can't check the river or the rain right now"
    assert FLOOD.advice_for(NOT_CHECKED) == ["Listen for DMC news.", "Call 117 to ask."]


def test_heavy_rain_is_only_an_alert_where_water_has_not_reached_before():
    _, fairly_heavy, heavy, very_heavy = FLOOD.rain_levels
    assert FLOOD.rain_here(heavy, happened_here=True) == heavy
    assert FLOOD.rain_here(heavy, happened_here=False).key == "alert"
    assert FLOOD.rain_here(fairly_heavy, happened_here=False) == fairly_heavy
    assert FLOOD.rain_here(very_heavy, happened_here=False) == very_heavy  # a red warning is never lowered
