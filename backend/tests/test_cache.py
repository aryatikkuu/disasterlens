"""Remembering answers, without ever filling the memory."""

from app import cache


def test_the_oldest_answers_are_forgotten_first(monkeypatch):
    monkeypatch.setattr(cache, "MOST", 2)
    asked = []

    @cache.cached(seconds=60)
    def double(number: int) -> int:
        asked.append(number)
        return number * 2

    for number in (1, 2, 2, 3, 1):
        assert double(number) == number * 2
    assert asked == [1, 2, 3, 1]  # 2 was remembered; 1 was forgotten once 3 came
