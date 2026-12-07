"""Real data written out as plain facts for the AI to work from."""

from ..clock import local_time
from ..models import GaugeStatus, MetWarning, Outlook, PlaceStatus, PublicWarning


def describe_gauges(statuses: list[GaugeStatus]) -> str:
    """One line per gauge above normal, with the numbers exactly as measured, then which are normal or silent."""
    if not statuses:
        return "There are no river readings right now, so river levels are not known."
    lines = [
        f"- {s.gauge.name} gauge on the {s.gauge.basin} ({s.gauge.district} District): "
        f"{s.severity.label}{'' if s.fresh else ' when it last reported, over 6 hours ago'}. Level {s.level}, "
        f"warning steps (alert, minor flood, major flood) {s.gauge.steps}, change per hour {s.rise_per_hour}."
        for s in statuses if s.severity.rank > 0
    ] or ["No river gauge that is reporting is above its normal level."]
    normal = [f"{s.gauge.name} ({s.gauge.basin}, {s.level})" for s in statuses if s.fresh and s.severity.rank == 0]
    if normal:
        lines.append(f"At a normal level: {', '.join(normal)}.")
    silent = [s.gauge.name for s in statuses if not s.fresh]
    if silent:
        lines.append(f"Silent for over 6 hours, so the river there is not known now: {', '.join(silent)}.")
    return "\n".join(lines)


def describe_outlook(outlook: Outlook | None) -> str:
    """One line per river that may reach Alert level, with the numbers behind it, then how sure that is, and
    the areas that may flood."""
    if not outlook or not outlook.rivers:
        return "Whether rivers may rise or areas may flood can't be estimated right now."
    lines = [
        f"- {river.text} Chance: {river.chance.label}. It is in {river.gauge.district} District, at {river.level} now. "
        f"Alert level is {river.gauge.steps[0]}. Rain forecast there: {river.rain_mm} mm."
        for river in outlook.rising()
    ] or ["None of the rivers that could be checked looks likely to reach Alert level."]
    sure = [f"How sure this is: {fact}" for fact in outlook.tested]
    return "\n".join([
        "This app's own estimate for the next 24 hours, not an official warning:", *lines, *sure,
        *_describe_areas(outlook),
    ])


def _describe_areas(outlook: Outlook) -> list[str]:
    """The areas at risk of flooding, a line for each level of risk, then how sure that is."""
    names: dict[str, list[str]] = {}
    for risk in outlook.at_risk():
        names.setdefault(risk.risk.label, []).append(f"{risk.area.name} ({risk.area.district} District)")
    return [
        "This app's own estimate of where rain may bring floods in the next 3 days, not an official warning:",
        *(f"{label}: {', '.join(areas)}." for label, areas in names.items()),
        *([] if names else ["No area has more than a low risk."]),
        *(f"How sure this is: {fact}" for fact in outlook.areas_tested),
    ]


def describe_place(status: PlaceStatus) -> str:
    """A place: its warning level, the reasons, the numbers behind them, and what officials have said."""
    place, gauge, rain = status.place, status.gauge, status.rain
    lines = [
        f"Place: {'near ' if place.near else ''}{place.name}" + (f", {place.district} District" if place.district else ""),
        f"Warning level here: {status.severity.label}",
        *map(str, status.reasons),
        f"Standard advice for this level: {status.headline}. {' '.join(status.advice)}",
    ]
    if gauge:
        lines.append(
            f"River level at {gauge.gauge.name}: {gauge.level} at {local_time(gauge.time)}. "
            f"Warning steps there (alert, minor flood, major flood): {gauge.gauge.steps}."
        )
    if rain:
        lines.append(f"Rain forecast: {rain.next_24h_mm} mm in the next day, {rain.next_72h_mm} mm in the next 3 days.")
    if status.outlook:
        lines.append(f"This app's own estimate for the next 24 hours, not an official warning: {status.outlook.text}")
    if status.flood_risk:
        risk = status.flood_risk
        lines.append(
            f"This app's own estimate of a flood in {risk.area.name} in the next 3 days, not an official warning: "
            f"{risk.risk.label}. Rain forecast in or around it: {risk.rain_mm} mm. Floods become more likely from "
            f"about {risk.rain_steps[0]} mm."
        )
    return "\n".join([*lines, *describe_official(status.warnings, status.met_warnings)])


def describe_official(approved: list[PublicWarning], met: list[MetWarning]) -> list[str]:
    """What officials have said: one line for each thing approved here, and for each Met warning."""
    return [
        *(f"Official {item.kind}, approved by the DMC: {item.text.en}" for item in approved),
        *(f"Department of Meteorology warning: {item.headline['en']}. {item.description['en']}" for item in met),
    ]
