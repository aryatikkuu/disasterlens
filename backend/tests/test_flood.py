"""The flood rules decide warning levels from real numbers, so they must be exact."""

from app.hazards import FLOOD, UNKNOWN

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


def test_unknown_gets_the_normal_advice():
    assert FLOOD.headline_for(UNKNOWN) == FLOOD.headlines[0]
    assert FLOOD.advice_for(UNKNOWN) == list(FLOOD.advice[0])


def test_rain_alone_raises_a_place_to_alert_only_where_water_has_not_reached_before():
    heavy, fairly_heavy = FLOOD.rain_levels[2], FLOOD.rain_levels[1]
    assert FLOOD.rain_here(heavy, happened_here=True) == heavy
    assert FLOOD.rain_here(heavy, happened_here=False).key == "alert"
    assert FLOOD.rain_here(fairly_heavy, happened_here=False) == fairly_heavy
