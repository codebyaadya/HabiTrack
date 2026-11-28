"""Predefined habits and 4 weeks of example tracking data (the test fixture).

The brief asks for five predefined habits (at least one daily and one weekly)
with four weeks of example completion data. The data here is generated
*deterministically* relative to a reference date so that it is both realistic
for a first run of the app and reproducible inside the test suite.

The completion patterns are intentionally varied so that the analytics produce
interesting results:

* **Brush teeth** (daily) — completed almost every day, two days missed.
* **Morning exercise** (daily) — sparse; the habit the user struggles with most.
* **Read 30 minutes** (daily) — a long unbroken run, broken once → longest streak.
* **Weekly review** (weekly) — completed all four weeks → a 4-week streak.
* **Tidy apartment** (weekly) — one week skipped → a broken weekly streak.
"""

from __future__ import annotations

from datetime import datetime, date, time, timedelta
from typing import List

from .habit import Habit

#: Length of the example window, in days.
WINDOW_DAYS = 28

# Day offsets (0 = WINDOW_DAYS-1 days ago ... WINDOW_DAYS-1 = the reference day)
# at which each *daily* habit was completed.
_BRUSH_TEETH = [d for d in range(WINDOW_DAYS) if d not in (10, 20)]
_MORNING_EXERCISE = [0, 2, 4, 5, 7, 9, 11, 14, 16, 18, 21, 23, 25, 27]
_READ = [d for d in range(WINDOW_DAYS) if d not in (14, 15)]

# Day offsets for the *weekly* habits (spaced 7 days apart → distinct weeks).
_WEEKLY_REVIEW = [6, 13, 20, 27]          # all four weeks
_TIDY_APARTMENT = [6, 20, 27]             # week containing offset 13 skipped


def _stamp(reference: date, days_ago_offset: int, at: time) -> datetime:
    """Turn a day offset into a concrete completion :class:`datetime`."""
    day = reference - timedelta(days=(WINDOW_DAYS - 1 - days_ago_offset))
    return datetime.combine(day, at)


def predefined_habits(reference: date | None = None) -> List[Habit]:
    """Build the five predefined habits with their example completion data.

    :param reference: The most recent day of the example window. Defaults to
        today. Pass a fixed date for deterministic tests.
    """
    reference = reference or date.today()
    created = datetime.combine(
        reference - timedelta(days=WINDOW_DAYS - 1), time(7, 0)
    )

    specs = [
        ("Brush teeth", "Brush your teeth in the morning and evening",
         "daily", _BRUSH_TEETH, time(8, 0)),
        ("Morning exercise", "Do at least 20 minutes of exercise",
         "daily", _MORNING_EXERCISE, time(7, 30)),
        ("Read 30 minutes", "Read a book for at least 30 minutes",
         "daily", _READ, time(21, 0)),
        ("Weekly review", "Review goals and plan the upcoming week",
         "weekly", _WEEKLY_REVIEW, time(18, 0)),
        ("Tidy apartment", "Clean and tidy the whole apartment",
         "weekly", _TIDY_APARTMENT, time(11, 0)),
    ]

    habits: List[Habit] = []
    for name, task, periodicity, offsets, at in specs:
        completions = [_stamp(reference, off, at) for off in offsets]
        habits.append(
            Habit(
                name=name,
                task_specification=task,
                periodicity=periodicity,
                created_at=created,
                completions=completions,
            )
        )
    return habits


def seed_database(db, reference: date | None = None) -> int:
    """Load the predefined habits into ``db``, skipping any that already exist.

    :param db: A :class:`~habit_tracker.database.HabitDB` instance.
    :returns: The number of habits that were newly inserted.
    """
    existing = set(db.get_all_habits() and
                   [h.name for h in db.get_all_habits()])
    inserted = 0
    for habit in predefined_habits(reference):
        if habit.name in existing:
            continue
        db.add_habit(habit)
        inserted += 1
    return inserted
