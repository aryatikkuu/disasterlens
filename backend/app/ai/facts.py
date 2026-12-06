"""Real data written out as plain facts for the AI to work from."""

from ..models import GaugeStatus, PlaceStatus


def describe_gauges(statuses: list[GaugeStatus]) -> str:
    """One line per gauge above normal, with the numbers exactly as measured."""
    if not statuses:
        return "There are no river readings right now, so river levels are not known."
    raised = [status for status in statuses if status.severity.rank > 0]
    if not raised:
        return "No river gauge in Sri Lanka is above its normal level."
    return "\n".join(
        f"- {s.gauge.name} gauge on the {s.gauge.basin} ({s.gauge.district} District): "
        f"{s.severity.label}. Level {s.level}, "
        f"warning steps (alert, minor flood, major flood) {s.gauge.steps}, change per hour {s.rise_per_hour}."
        for s in raised
    )


def describe_place(status: PlaceStatus) -> str:
    """The person's place: its warning level, the reasons, and any official warnings."""
    place = status.place
    lines = [
        f"Place: {'near ' if place.near else ''}{place.name}" + (f", {place.district} District" if place.district else ""),
        f"Warning level here: {status.severity.label}",
        *map(str, status.reasons),
        f"Standard advice for this level: {status.headline}. {' '.join(status.advice)}",
    ]
    lines += [f"Approved official warning: {warning.text.en}" for warning in status.warnings]
    lines += [
        f"Department of Meteorology warning: {warning.headline['en']}. {warning.description['en']}"
        for warning in status.met_warnings
    ]
    return "\n".join(lines)
