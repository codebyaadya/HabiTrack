"""Analytics for the habit tracker, written in a functional style.

Every function in this module is a *pure function*: it takes a list of
:class:`~habit_tracker.habit.Habit` objects (and possibly a parameter), returns
a value, and never mutates its inputs or any global state. The implementations
deliberately lean on the functional toolkit — ``map``, ``filter`` and
``functools.reduce`` — rather than imperative loops, as required by the brief.
"""

from __future__ import annotations

from functools import reduce
from typing import List, Optional

from .habit import Habit


def list_all_habits(habits: List[Habit]) -> List[str]:
    """Return the names of all currently tracked habits."""
    return list(map(lambda h: h.name, habits))


def habits_by_periodicity(habits: List[Habit], periodicity: str) -> List[str]:
    """Return the names of all habits sharing a given periodicity.

    :param periodicity: ``"daily"`` or ``"weekly"``.
    """
    return list(
        map(
            lambda h: h.name,
            filter(lambda h: h.periodicity == periodicity, habits),
        )
    )


def longest_streak_all(habits: List[Habit]) -> int:
    """Return the longest run streak across *all* defined habits."""
    return reduce(lambda best, h: max(best, h.longest_streak()), habits, 0)


def longest_streak_for_habit(habits: List[Habit], name: str) -> int:
    """Return the longest run streak for a single habit, by name.

    :returns: The longest streak, or ``0`` if no habit with that name exists.
    """
    matches = list(filter(lambda h: h.name == name, habits))
    return matches[0].longest_streak() if matches else 0


# ---------------------------------------------------------------------- #
# Extra analytics beyond the minimal requirements
# ---------------------------------------------------------------------- #
def current_streaks(habits: List[Habit]) -> List[tuple]:
    """Return ``(name, current_streak)`` pairs for every habit."""
    return list(map(lambda h: (h.name, h.current_streak()), habits))


def most_struggled(habits: List[Habit]) -> Optional[str]:
    """Return the name of the habit with the most broken periods.

    This answers the "which habit did I struggle with most?" question.
    Returns ``None`` when there are no habits.
    """
    if not habits:
        return None
    return reduce(
        lambda worst, h: h if h.break_count() > worst.break_count() else worst,
        habits,
    ).name


def struggle_report(habits: List[Habit]) -> List[tuple]:
    """Return ``(name, break_count)`` pairs sorted from most to least struggled."""
    pairs = list(map(lambda h: (h.name, h.break_count()), habits))
    return sorted(pairs, key=lambda pair: pair[1], reverse=True)
