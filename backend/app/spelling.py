"""Comparing Sri Lankan place names, which are spelled in many ways in English."""

import re


def letters(name: str) -> str:
    """e.g. "Nuwara Eliya" -> "nuwaraeliya"."""
    return re.sub(r"[^a-z]", "", name.lower())


def sounds(name: str) -> str:
    """Roughly how a Sinhala or Tamil name sounds, as English spellings differ: "th" is "t",
    "v" is "w", a nasal before b, d or g may be left out, double letters count once, vowels
    after the first letter are ignored, and so is a closing "Korale" (an old word for the area).
    So "Tissamaharama" matches "Thissamaharama", and "Ambangamuwa Korale" matches "Ambagamuwa"."""
    sound = letters(name).removesuffix("korale").replace("th", "t").replace("dh", "d").replace("v", "w")
    sound = re.sub(r"[nm](?=[bdg])", "", sound)
    sound = sound[:1] + re.sub(r"[aeiou]", "", sound[1:])
    return re.sub(r"(.)\1+", r"\1", sound)
