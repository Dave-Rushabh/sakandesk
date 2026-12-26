"""Your turn. Fill in the two functions, then run: python exercise.py

Look at tickets.py for help, not at the internet. Replace each `raise NotImplementedError`.
"""

tickets = [
    {"unit": "504", "urgency": "high", "language": "en"},
    {"unit": "602", "urgency": "emergency", "language": "ar"},
    {"unit": "203", "urgency": "normal", "language": "ar"},
]


def units_for_language(tickets, language):
    """Return the unit numbers of tickets in this language, for example ["602", "203"]."""
    raise NotImplementedError


def count_by_urgency(tickets):
    """Return a dictionary such as {"high": 1, "emergency": 1, "normal": 1}.

    Hint: counts.get(key, 0) gives 0 when the key isn't there yet.
    """
    raise NotImplementedError


if __name__ == "__main__":
    assert units_for_language(tickets, "ar") == ["602", "203"]
    assert units_for_language(tickets, "fr") == []
    assert count_by_urgency(tickets) == {"high": 1, "emergency": 1, "normal": 1}
    print("Both correct!")
