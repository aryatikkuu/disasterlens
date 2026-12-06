"""Real data written out as plain facts for the AI to work from."""

from ..models import GaugeStatus, MetWarning, PlaceStatus, PublicWarning, local_time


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
    return "\n".join([*lines, *describe_official(status.warnings, status.met_warnings)])


def describe_official(approved: list[PublicWarning], met: list[MetWarning]) -> list[str]:
    """What officials have said: one line for each thing approved here, and for each Met warning."""
    return [
        *(f"Official {item.kind}, approved by the DMC: {item.text.en}" for item in approved),
        *(f"Department of Meteorology warning: {item.headline['en']}. {item.description['en']}" for item in met),
    ]
