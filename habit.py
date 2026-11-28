"""Domain model for the habit tracking application.

This module defines :class:`Habit`, the central object-oriented building block
of the tracker. A habit bundles together:

* a ``name`` (a short, unique label),
* a ``task_specification`` (what the user actually has to do),
* a ``periodicity`` (``"daily"`` or ``"weekly"``),
* a ``created_at`` timestamp, and
* the full history of ``completions`` (when the task was checked off).

All streak-related logic lives here so that the rest of the application can
treat a habit as a self-contained unit.
"""

from __future__ import annotations

from datetime import datetime, date, timedelta
from typing import List, Optional, Union


class Habit:
    """A single habit and its completion history.

    A *streak* is a number of consecutive periods (days for daily habits,
    weeks for weekly habits) in which the habit was completed at least once,
    without any gap in between. Missing a period *breaks* the streak.
    """

    #: Periodicities the application supports.
    VALID_PERIODICITIES = ("daily", "weekly")

    def __init__(
        self,
        name: str,
        task_specification: str,
        periodicity: str,
        created_at: Optional[datetime] = None,
        completions: Optional[List[datetime]] = None,
        habit_id: Optional[int] = None,
    ) -> None:
        """Create a habit.

        :param name: Short, unique label for the habit (e.g. ``"Brush teeth"``).
        :param task_specification: Description of the task to perform.
        :param periodicity: Either ``"daily"`` or ``"weekly"``.
        :param created_at: When the habit was created. Defaults to *now*.
        :param completions: Pre-existing completion datetimes (used when loading
            a habit from the database or from a fixture).
        :param habit_id: Database primary key, if the habit is persisted.
        :raises ValueError: If ``periodicity`` is not supported.
        """
        if periodicity not in self.VALID_PERIODICITIES:
            raise ValueError(
                f"periodicity must be one of {self.VALID_PERIODICITIES}, "
                f"got {periodicity!r}"
            )
        self.id = habit_id
        self.name = name
        self.task_specification = task_specification
        self.periodicity = periodicity
        self.created_at = created_at or datetime.now()
        self.completions: List[datetime] = list(completions) if completions else []

    # ------------------------------------------------------------------ #
    # Completion handling
    # ------------------------------------------------------------------ #
    def complete(self, when: Optional[datetime] = None) -> datetime:
        """Check the habit off for a given moment (defaults to *now*).

        :param when: Timestamp of completion. Defaults to ``datetime.now()``.
        :returns: The recorded completion timestamp.
        """
        when = when or datetime.now()
        self.completions.append(when)
        return when

    # ------------------------------------------------------------------ #
    # Period helpers
    # ------------------------------------------------------------------ #
    @property
    def period_length(self) -> int:
        """Length of one period in days (``1`` for daily, ``7`` for weekly)."""
        return 1 if self.periodicity == "daily" else 7

    def period_key(self, moment: Union[datetime, date]) -> date:
        """Map a moment to the *start date* of the period it belongs to.

        For daily habits this is simply the date. For weekly habits it is the
        Monday of that ISO week, so that any two completions in the same week
        collapse to the same key.
        """
        d = moment.date() if isinstance(moment, datetime) else moment
        if self.periodicity == "daily":
            return d
        return d - timedelta(days=d.weekday())  # Monday of the week

    def completed_periods(self) -> List[date]:
        """Return the sorted, de-duplicated list of completed period keys."""
        return sorted({self.period_key(c) for c in self.completions})

    # ------------------------------------------------------------------ #
    # Streak analytics
    # ------------------------------------------------------------------ #
    def longest_streak(self) -> int:
        """Return the longest run of consecutive completed periods (ever)."""
        periods = self.completed_periods()
        if not periods:
            return 0
        step = timedelta(days=self.period_length)
        longest = current = 1
        for previous, current_period in zip(periods, periods[1:]):
            if current_period - previous == step:
                current += 1
                longest = max(longest, current)
            else:
                current = 1
        return longest

    def current_streak(self, reference: Optional[date] = None) -> int:
        """Return the streak ending at the most recent completed period.

        The streak is only considered *active* if the most recent completion
        falls within the current period or the one immediately before it.
        Otherwise the habit has already lapsed and the current streak is ``0``.

        :param reference: The "today" used to decide whether the streak is
            still active. Defaults to ``date.today()``.
        """
        periods = self.completed_periods()
        if not periods:
            return 0
        reference = reference or date.today()
        step = timedelta(days=self.period_length)
        current_key = self.period_key(reference)

        # If the last completion is more than one period in the past, the
        # streak has been broken and is no longer running.
        if current_key - periods[-1] > step:
            return 0

        streak = 1
        for i in range(len(periods) - 1, 0, -1):
            if periods[i] - periods[i - 1] == step:
                streak += 1
            else:
                break
        return streak

    def break_count(self) -> int:
        """Return how many periods were *missed* between first and last completion.

        This is a measure of how much the user struggled with the habit: a
        higher number means more broken periods inside the tracked window.
        """
        periods = self.completed_periods()
        if len(periods) < 2:
            return 0
        total_span = (periods[-1] - periods[0]).days // self.period_length + 1
        return total_span - len(periods)

    # ------------------------------------------------------------------ #
    # Dunder helpers
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return (
            f"Habit(name={self.name!r}, periodicity={self.periodicity!r}, "
            f"completions={len(self.completions)})"
        )
