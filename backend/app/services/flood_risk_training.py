"""Teaches the flood risk how much rain it takes to flood each area: from 15 years of recorded floods, and the
rain that fell before each. Also tests how often it would have been right.

Run with: python -m app.cli flood-risk
"""

from datetime import date, datetime, timedelta
from statistics import median

from ..clock import DAY, HOUR, SRI_LANKA_TIME
from ..geo import km_between, middle
from ..models import Phrase, Place, phrase
from ..sources.ds_divisions import DsDivisions
from ..sources.geocode import Geocoder
from ..sources.past_floods import FloodRecords
from ..sources.past_rain import PastForecasts, PastRain
from ..spelling import sounds
from .flood_risk import FILE, LEVELS, Area, FloodLessons, square
from .replay import ditwah

FIRST, LAST = date(2005, 1, 1), date(2019, 12, 31)  # the years with the most complete records
DAYS = 3  # how far ahead it looks
LATE = 1  # days later a flood may be recorded
NEXT_TO_KM = 15  # floods this close to an area's middle count too, as records can name the area beside it
CHANCES = (0.05, 0.2)  # where medium and high risk start: about 3 and 12 times the usual chance of a flood


def build_file() -> dict:
    """Learn how much rain floods each area, and save it and how well it did."""
    import numpy as np  # this and scikit-learn are in requirements-dev.txt, as the app itself doesn't need them
    from sklearn.linear_model import LogisticRegression

    places = [_place(name, outline) for name, outline in DsDivisions().all().items()]
    rain, floods = np.array(_rain(places)), np.array(_floods(places))
    near = np.array([[km_between(a.lat, a.lon, b.lat, b.lon) <= NEXT_TO_KM for b in places] for a in places])
    years = np.array([(FIRST + timedelta(day)).year for day in range(rain.shape[1])])

    def in_days(daily, days: int):
        """For each day, the total of that day and the ones after it."""
        ahead = [np.roll(daily, -day, axis=1) for day in range(days)]
        return sum(ahead)[:, :-DAYS - LATE]

    rain_ahead = np.sqrt(in_days(rain, DAYS))  # the square root, as the first 50 mm matter more than the next
    flooded = near @ in_days(floods, DAYS + LATE) > 0
    years = years[:rain_ahead.shape[1]]

    def learn(seen):
        """The chance of a flood, from the rain ahead and how often each area flooded, in the years seen."""
        often = np.log1p((near @ floods[:, :len(seen)][:, seen].sum(1)) / near.sum(1))
        signs = np.stack([rain_ahead, np.broadcast_to(often[:, None], rain_ahead.shape)], -1)
        model = LogisticRegression().fit(signs[:, seen].reshape(-1, 2), flooded[:, seen].ravel())
        return model, signs, often

    # The test: a year at a time, after learning only from the other years. It never saw what it is tested on.
    said = np.zeros(rain_ahead.shape, int)
    for year in set(years):
        model, signs, _ = learn(years != year)
        chances = model.predict_proba(signs[:, years == year].reshape(-1, 2))[:, 1]
        said[:, years == year] = np.digitize(chances, CHANCES).reshape(len(places), -1)
    right = [float(flooded[said == level.rank].mean()) for level in LEVELS]
    before = np.maximum.reduce([np.roll(said, day, axis=1) for day in range(DAYS)])
    seen_coming = float((before[floods[:, :len(years)] > 0] > 0).mean())

    model, _, often = learn(years > 0)
    by_rain, by_often = model.coef_[0]
    needed = [
        ((np.log(chance / (1 - chance)) - model.intercept_[0] - by_often * often) / by_rain).clip(0) ** 2
        for chance in CHANCES
    ]
    areas = [
        Area(place=place, rain_steps=[round(float(mm)) for mm in steps]) for place, *steps in zip(places, *needed)
    ]
    tested = [
        phrase(
            "Tested on 15 years of past floods: when it said High risk, there was a flood in or beside the area "
            "{high} times out of 100. When it said Medium risk, {medium} times. When it said Low risk, {low}.",
            high=round(100 * right[2]), medium=round(100 * right[1]), low=round(100 * right[0]),
        ),
        _before_ditwah(areas),
        phrase(
            "It saw {seen} out of 100 floods coming, so a low risk never means no risk.", seen=round(100 * seen_coming)
        ),
    ]
    FILE.write_text(FloodLessons(areas=areas, tested=tested).model_dump_json(indent=1), encoding="utf-8")
    return {"areas": len(areas), "floods": int(floods.sum()), "tested": [str(fact) for fact in tested]}


def _place(name: str, outline: dict) -> Place:
    """A DS division's middle, district, and the Sinhala and Tamil names of the town it is named after."""
    lat, lon = (round(degrees, 4) for degrees in middle(outline))
    towns = Geocoder().search(name, typing=True)
    names = next((town.names for town in towns if sounds(town.name) == sounds(name)
                  and km_between(lat, lon, town.lat, town.lon) <= NEXT_TO_KM), {})
    return Place(name=name, names=names, district=Geocoder().name_of(lat, lon).district, lat=lat, lon=lon)


def _rain(places: list[Place]) -> list[list[float]]:
    """The rain that fell at each place, every day. Asked for once in each square of the rain's own map."""
    squares = {square(place) for place in places}
    fell = {(lat, lon): PastRain().daily_mm(lat, lon, FIRST, LAST) for lat, lon in squares}
    return [fell[square(place)] for place in places]


def _floods(places: list[Place]) -> list[list[int]]:
    """Whether a flood was recorded at each place, every day."""
    divisions, happened = DsDivisions(), set(FloodRecords().fetch())
    days = {(divisions.find(flood.division), flood.day) for flood in happened}
    every_day = [FIRST + timedelta(day) for day in range((LAST - FIRST).days + 1)]
    return [[int((place.name, day) in days) for day in every_day] for place in places]


def _before_ditwah(areas: list[Area]) -> Phrase:
    """What it would have said before Cyclone Ditwah, from the forecasts as they were given then."""
    divisions, replay = DsDivisions(), ditwah()
    by_name = {area.place.name: area for area in areas}
    floods = {}  # gauge id -> how many hours before the river flooded it said High risk, or None if it did not
    for gauge in replay.gauges:
        area, flooded = by_name.get(divisions.at(gauge.lat, gauge.lon)), replay.reached[gauge.id][1]
        if not area or not flooded:
            continue
        day = datetime.fromtimestamp(flooded, SRI_LANKA_TIME).date()
        forecasts = PastForecasts().next_mm(
            *square(area.place), day - timedelta(DAYS + 2), day + timedelta(DAYS + 2), days=DAYS
        )
        lately = [time for time in forecasts if flooded - DAYS * DAY <= time < flooded]
        high = [time for time in lately if forecasts[time] >= area.rain_steps[-1]]
        floods[gauge.id] = (flooded - high[0]) / HOUR if high else None
    seen = [hours for hours in floods.values() if hours is not None]
    return phrase(
        "Before Cyclone Ditwah's floods in 2025, it would have said High risk at {seen} of the {all} river gauges that "
        "flooded, about {days} days before.",
        seen=len(seen), all=len(floods), days=round(median(seen) / 24),
    )
