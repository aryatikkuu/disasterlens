"""Divisional Secretariat (DS) division outlines, so warnings and flood records that name DS divisions can
be matched to places and drawn on the map.

From geoBoundaries (Sri Lanka, ADM3), made by OCHA from the Survey Department of Sri Lanka's
boundaries. Licence: Creative Commons Attribution 3.0 IGO. Refresh the saved copy with
`python -m app.cli ds-divisions`.
"""

from functools import cache

from ..files import DATA
from ..geo import inside
from ..spelling import letters, sounds
from .outlines import load_outlines, save_outlines

FILE = DATA / "ds_divisions.geojson"
# Names warnings and flood records have used instead of a DS division's own name, each checked on the map.
ALIASES = {
    "Mullaitivu": "Maritimepattu",  # the town, which lies in Maritimepattu
    "Avissawella": "Seethawaka",  # the town, which lies in Seethawaka
    "Hanwella": "Seethawaka",  # the same
    "Weke": "Dompe",  # its old name, which the Met Department still uses
    "Kesdewa": "Kesbewa",  # a typo
    "Galle Four Gravets": "Galle4Gravets",
    "Trincomalee Town and Gravets": "Town & Gravets",
    "Kandy Four Gravets & Gangawata": "Gangawata Korale",
    "Laggala Pallegama": "Laggala",
    "Meegahakivula": "Meegahakiula",
    "Meegahakiwula": "Meegahakiula",
    "Mahawa": "Maho",  # not Mahawewa, which sounds like it
    "Mundalama": "Mundel",
    "Eragama": "Irakkamam",
    "Kalmunai Tamil": "Kalmunai",
    "Katupotha": "Panduwasnuwara East",
    "Island North": "Islands North (Kayts)",
    "Vadamaradchi East": "Vadamaradchchi East",
    "Vadamaradchi South-west": "Vadamaradchchi South-West (Karaveddy)",
    "Verugal/ Echchalampattai": "Verugal",
    "Dickwella": "Dikwella",
    "Addalachchenai": "Addalaichenai",
    "Sayinthamarathu": "Sainthamaruthu",
}
# Newer DS divisions, which the outlines do not have yet, and the older ones they were made from.
NEWER = {
    "Kothmale East": ("Kothmale",),
    "Kothmale West": ("Kothmale",),
    "Mathurata": ("Hanguranketha", "Walapane"),  # made from the first, but its town is in the second's outline
    "Nildandahinna": ("Walapane",),
    "Norwood": ("Ambagamuwa",),
    "Thalawakele": ("Nuwara Eliya",),
}


class DsDivisions:
    """Finds DS divisions by name, allowing for different English spellings, or by a point inside them."""

    def all(self) -> dict[str, dict]:
        """Every DS division's name and GeoJSON outline."""
        return _outlines()

    def find(self, name: str) -> str | None:
        """The DS division with this name, as it is spelled here, or None if none matches."""
        exact, similar = _indexes()
        return exact.get(letters(name)) or similar.get(sounds(name))

    def holding(self, name: str) -> list[str]:
        """The DS divisions here that hold the one with this name: itself, or those a newer one was made from."""
        parents = next((parents for newer, parents in NEWER.items() if sounds(newer) == sounds(name)), (name,))
        return [found for found in map(self.find, parents) if found]

    def outline(self, name: str) -> dict | None:
        """The GeoJSON outline of the DS division with this name, or None if none matches."""
        return _outlines().get(self.find(name))

    def at(self, lat: float, lon: float) -> str | None:
        """The DS division a point is in."""
        return next((name for name, outline in _outlines().items() if inside(lat, lon, outline)), None)


@cache
def _outlines() -> dict[str, dict]:
    return dict(load_outlines(FILE))


@cache
def _indexes() -> tuple[dict[str, str], dict[str, str]]:
    """Every name by its letters, with and without its part in brackets or by an alias, and by how it sounds where
    that is unique (three pairs, such as Galgamuwa and Galigamuwa, sound alike, so they need the exact name)."""
    spellings = [(part, name) for name in _outlines() for part in {name, name.split("(")[0]}]
    exact = {letters(part): name for part, name in [*spellings, *ALIASES.items()]}
    by_sound: dict[str, set[str]] = {}
    for part, name in spellings:
        by_sound.setdefault(sounds(part), set()).add(name)
    return exact, {sound: names.pop() for sound, names in by_sound.items() if len(names) == 1}


def build_file() -> dict:
    """Download the outlines once and save them. Run with: python -m app.cli ds-divisions"""
    return save_outlines("ADM3", FILE)
