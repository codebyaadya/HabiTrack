"""Unit tests for the SQLite persistence layer."""

from datetime import datetime

import pytest

from habit_tracker.database import HabitDB
from habit_tracker.habit import Habit


def test_add_and_get_roundtrip():
    with HabitDB(":memory:") as db:
        habit = Habit("Test", "do the thing", "daily",
                      completions=[datetime(2025, 1, 1, 8, 0)])
        db.add_habit(habit)
        loaded = db.get_habit("Test")
        assert loaded is not None
        assert loaded.name == "Test"
        assert loaded.periodicity == "daily"
        assert len(loaded.completions) == 1


def test_duplicate_name_rejected():
    with HabitDB(":memory:") as db:
        db.add_habit(Habit("Test", "task", "daily"))
        with pytest.raises(ValueError):
            db.add_habit(Habit("Test", "task", "weekly"))


def test_delete_habit():
    with HabitDB(":memory:") as db:
        db.add_habit(Habit("Test", "task", "daily"))
        assert db.delete_habit("Test") is True
        assert db.get_habit("Test") is None
        assert db.delete_habit("Test") is False


def test_delete_cascades_completions():
    with HabitDB(":memory:") as db:
        db.add_habit(Habit("Test", "task", "daily"))
        db.complete_habit("Test", datetime(2025, 1, 1, 8, 0))
        db.delete_habit("Test")
        # Re-adding with the same name should start with zero completions.
        db.add_habit(Habit("Test", "task", "daily"))
        assert db.get_habit("Test").completions == []


def test_complete_unknown_habit_raises():
    with HabitDB(":memory:") as db:
        with pytest.raises(ValueError):
            db.complete_habit("Nope")


def test_get_all_habits(db):
    # 'db' fixture is pre-loaded with the 5 predefined habits.
    assert len(db.get_all_habits()) == 5
