"""Divisional Secretariat (DS) division outlines, so warnings that name DS divisions can be
matched to places and drawn on the map.

From geoBoundaries (Sri Lanka, ADM3), made by OCHA from the Survey Department of Sri Lanka's
boundaries. Licence: Creative Commons Attribution 3.0 IGO. Refresh the saved copy with
`python -m app.cli ds-divisions`.
"""

from pathlib import Path

from ..cache import cached
from ..spelling import letters, sounds
from .outlines import load_outlines, save_outlines

FILE = Path(__file__).parent.parent / "data" / "ds_divisions.geojson"
# Names warnings have used instead of a DS division's own name, each checked on the map.
ALIASES = {
    "Mullaitivu": "Maritimepattu",  # the town, which lies in Maritimepattu
    "Avissawella": "Seethawaka",  # the town, which lies in Seethawaka
    "Kesdewa": "Kesbewa",  # a typo
}


class DsDivisions:
    """Finds a DS division's outline by name, allowing for different English spellings."""

    def outline(self, name: str) -> dict | None:
        """The GeoJSON outline of the DS division with this name, or None if none matches."""
        exact, similar = _indexes()
        name = ALIASES.get(name, name)
        return exact.get(letters(name)) or similar.get(sounds(name))


@cached(seconds=10**9)
def _indexes() -> tuple[dict, dict]:
    """Every outline by its name's letters, and by how its name sounds where that is unique
    (three pairs, such as Galgamuwa and Galigamuwa, sound alike, so they need the exact name)."""
    divisions = load_outlines(FILE)
    exact = {letters(name): outline for name, outline in divisions}
    by_sound: dict[str, list[dict]] = {}
    for name, outline in divisions:
        by_sound.setdefault(sounds(name), []).append(outline)
    return exact, {sound: found[0] for sound, found in by_sound.items() if len(found) == 1}


def build_file() -> dict:
    """Download the outlines once and save them. Run with: python -m app.cli ds-divisions"""
    return save_outlines("ADM3", FILE)
