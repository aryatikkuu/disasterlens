"""Finding DS division outlines by the names warnings use, which are spelled in many ways."""

from app.geo import inside
from app.sources.ds_divisions import DsDivisions

TOWNS = {  # a point in each DS division
    "Tissamaharama": (6.28, 81.29),
    "Horowpathana": (8.56, 80.86),
    "Maritimepattu": (9.2671, 80.8142),  # Mullaitivu town
    "Seethawaka": (6.9533, 80.2100),  # Avissawella town
    "Dompe": (6.9497, 80.0583),
}


def test_different_spellings_find_the_same_division():
    divisions = DsDivisions()
    for name, official in [
        ("Thissamaharama", "Tissamaharama"),
        ("Horowupotana", "Horowpathana"),
        ("Mullaitivu", "Maritimepattu"),
        ("Weke", "Dompe"),
        ("Avissawella", "Seethawaka"),
    ]:
        assert inside(*TOWNS[official], divisions.outline(name)), name
    assert divisions.find("Thenmaradchi") == "Thenmaradchi (Chavakachcheri)"


def test_a_point_is_in_one_division():
    assert DsDivisions().at(*TOWNS["Seethawaka"]) == "Seethawaka"
    assert DsDivisions().at(6.0, 79.0) is None  # at sea


def test_names_that_sound_alike_need_the_exact_spelling():
    divisions = DsDivisions()
    assert divisions.outline("Galgamuwa") != divisions.outline("Galigamuwa")
    assert divisions.outline("Galgamuwa") and divisions.outline("Galigamuwa")
    assert divisions.outline("Nowhere") is None
