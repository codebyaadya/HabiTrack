"""Unit tests for the functional analytics module."""

from habit_tracker import analytics


def test_list_all_habits(sample_habits):
    names = analytics.list_all_habits(sample_habits)
    assert set(names) == {
        "Brush teeth", "Morning exercise", "Read 30 minutes",
        "Weekly review", "Tidy apartment",
    }


def test_habits_by_periodicity(sample_habits):
    daily = analytics.habits_by_periodicity(sample_habits, "daily")
    weekly = analytics.habits_by_periodicity(sample_habits, "weekly")
    assert set(daily) == {"Brush teeth", "Morning exercise", "Read 30 minutes"}
    assert set(weekly) == {"Weekly review", "Tidy apartment"}


def test_longest_streak_all(sample_habits):
    # Read 30 minutes has the longest run (14 days).
    assert analytics.longest_streak_all(sample_habits) == 14


def test_longest_streak_for_habit(sample_habits):
    assert analytics.longest_streak_for_habit(sample_habits, "Weekly review") == 4
    assert analytics.longest_streak_for_habit(sample_habits, "Does not exist") == 0


def test_most_struggled(sample_habits):
    # Morning exercise has the most broken periods.
    assert analytics.most_struggled(sample_habits) == "Morning exercise"


def test_struggle_report_is_sorted(sample_habits):
    report = analytics.struggle_report(sample_habits)
    breaks = [b for _, b in report]
    assert breaks == sorted(breaks, reverse=True)
    assert report[0][0] == "Morning exercise"


def test_analytics_do_not_mutate_input(sample_habits):
    before = [len(h.completions) for h in sample_habits]
    analytics.longest_streak_all(sample_habits)
    analytics.most_struggled(sample_habits)
    after = [len(h.completions) for h in sample_habits]
    assert before == after
