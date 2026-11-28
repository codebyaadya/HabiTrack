"""Unit tests for the :class:`Habit` class and its streak logic."""

from datetime import datetime, date, timedelta

import pytest

from habit_tracker.habit import Habit
from tests.conftest import REFERENCE


# ---------------------------------------------------------------------- #
# Construction & validation
# ---------------------------------------------------------------------- #
def test_rejects_invalid_periodicity():
    with pytest.raises(ValueError):
        Habit("x", "task", "monthly")


def test_complete_records_timestamp():
    h = Habit("x", "task", "daily")
    when = datetime(2025, 1, 1, 9, 0)
    h.complete(when)
    assert h.completions == [when]


# ---------------------------------------------------------------------- #
# Daily streaks (hand-crafted data)
# ---------------------------------------------------------------------- #
def _daily(*day_numbers):
    """Build a daily habit completed on the given day-of-January-2025 numbers."""
    return Habit(
        "daily-habit", "task", "daily",
        completions=[datetime(2025, 1, n, 8, 0) for n in day_numbers],
    )


def test_longest_streak_no_completions_is_zero():
    assert Habit("x", "task", "daily").longest_streak() == 0


def test_longest_streak_unbroken_run():
    assert _daily(1, 2, 3, 4, 5).longest_streak() == 5


def test_longest_streak_with_gap():
    # 1,2,3 then gap, then 5,6 -> longest run is 3
    assert _daily(1, 2, 3, 5, 6).longest_streak() == 3


def test_duplicate_same_day_counts_once():
    h = Habit(
        "x", "task", "daily",
        completions=[datetime(2025, 1, 1, 8, 0), datetime(2025, 1, 1, 20, 0)],
    )
    assert h.longest_streak() == 1


def test_current_streak_counts_trailing_run():
    h = _daily(1, 2, 3, 4, 5)
    assert h.current_streak(reference=date(2025, 1, 5)) == 5


def test_current_streak_zero_when_lapsed():
    h = _daily(1, 2, 3)
    # Reference far in the future -> the streak is no longer active.
    assert h.current_streak(reference=date(2025, 2, 1)) == 0


# ---------------------------------------------------------------------- #
# Weekly streaks
# ---------------------------------------------------------------------- #
def test_weekly_streak_consecutive_weeks():
    base = date(2025, 1, 6)  # a Monday
    completions = [datetime.combine(base + timedelta(weeks=w), datetime.min.time())
                   for w in range(4)]
    h = Habit("weekly", "task", "weekly", completions=completions)
    assert h.longest_streak() == 4


def test_weekly_streak_broken_by_skipped_week():
    base = date(2025, 1, 6)
    weeks = [0, 1, 3]  # week 2 skipped
    completions = [datetime.combine(base + timedelta(weeks=w), datetime.min.time())
                   for w in weeks]
    h = Habit("weekly", "task", "weekly", completions=completions)
    assert h.longest_streak() == 2


# ---------------------------------------------------------------------- #
# Break counting
# ---------------------------------------------------------------------- #
def test_break_count():
    # Days 1,2,4,5 -> day 3 missing -> 1 break
    assert _daily(1, 2, 4, 5).break_count() == 1


# ---------------------------------------------------------------------- #
# Fixture data expectations
# ---------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "name, expected_longest",
    [
        ("Brush teeth", 10),
        ("Morning exercise", 2),
        ("Read 30 minutes", 14),
        ("Weekly review", 4),
        ("Tidy apartment", 2),
    ],
)
def test_fixture_longest_streaks(sample_habits, name, expected_longest):
    habit = next(h for h in sample_habits if h.name == name)
    assert habit.longest_streak() == expected_longest
