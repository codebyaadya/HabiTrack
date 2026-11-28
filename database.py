"""Persistence layer for the habit tracker, backed by SQLite.

State is stored across user sessions in a small relational database with two
tables:

* ``habits`` — one row per habit (name, task, periodicity, creation time).
* ``completions`` — one row per check-off, linked to a habit by foreign key.

The :class:`HabitDB` class hides all SQL behind a small, intention-revealing
API and converts rows back into :class:`~habit_tracker.habit.Habit` objects.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import List, Optional

from .habit import Habit

#: Format used to serialise datetimes to/from text columns.
DT_FORMAT = "%Y-%m-%d %H:%M:%S"


def _parse(value: str) -> datetime:
    """Parse a stored timestamp string back into a :class:`datetime`."""
    return datetime.strptime(value, DT_FORMAT)


def _format(value: datetime) -> str:
    """Serialise a :class:`datetime` to the stored string format."""
    return value.strftime(DT_FORMAT)


class HabitDB:
    """A thin, well-typed wrapper around an SQLite habit database."""

    def __init__(self, db_path: str = "habits.db") -> None:
        """Open (and if necessary create) the database at ``db_path``.

        Use ``":memory:"`` for a transient in-memory database (handy for tests).
        """
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_tables()

    # ------------------------------------------------------------------ #
    # Schema
    # ------------------------------------------------------------------ #
    def _create_tables(self) -> None:
        """Create the ``habits`` and ``completions`` tables if they do not exist."""
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS habits (
                id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                name               TEXT    NOT NULL UNIQUE,
                task_specification TEXT    NOT NULL,
                periodicity        TEXT    NOT NULL,
                created_at         TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS completions (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id     INTEGER NOT NULL,
                completed_at TEXT    NOT NULL,
                FOREIGN KEY (habit_id) REFERENCES habits (id) ON DELETE CASCADE
            );
            """
        )
        self.conn.commit()

    # ------------------------------------------------------------------ #
    # Write operations
    # ------------------------------------------------------------------ #
    def add_habit(self, habit: Habit) -> Habit:
        """Insert a new habit (and any completions it already carries).

        :returns: The same habit, with its ``id`` populated.
        :raises ValueError: If a habit with the same name already exists.
        """
        try:
            cur = self.conn.execute(
                "INSERT INTO habits (name, task_specification, periodicity, created_at) "
                "VALUES (?, ?, ?, ?)",
                (
                    habit.name,
                    habit.task_specification,
                    habit.periodicity,
                    _format(habit.created_at),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"A habit named {habit.name!r} already exists.") from exc

        habit.id = cur.lastrowid
        for moment in habit.completions:
            self.conn.execute(
                "INSERT INTO completions (habit_id, completed_at) VALUES (?, ?)",
                (habit.id, _format(moment)),
            )
        self.conn.commit()
        return habit

    def delete_habit(self, name: str) -> bool:
        """Delete a habit (and its completions) by name.

        :returns: ``True`` if a habit was deleted, ``False`` otherwise.
        """
        cur = self.conn.execute("DELETE FROM habits WHERE name = ?", (name,))
        self.conn.commit()
        return cur.rowcount > 0

    def complete_habit(self, name: str, when: Optional[datetime] = None) -> datetime:
        """Record a completion for the habit named ``name``.

        :raises ValueError: If no such habit exists.
        """
        habit = self.get_habit(name)
        if habit is None:
            raise ValueError(f"No habit named {name!r}.")
        when = when or datetime.now()
        self.conn.execute(
            "INSERT INTO completions (habit_id, completed_at) VALUES (?, ?)",
            (habit.id, _format(when)),
        )
        self.conn.commit()
        return when

    # ------------------------------------------------------------------ #
    # Read operations
    # ------------------------------------------------------------------ #
    def _row_to_habit(self, row: sqlite3.Row) -> Habit:
        """Build a fully-populated :class:`Habit` from a ``habits`` row."""
        completions = [
            _parse(r["completed_at"])
            for r in self.conn.execute(
                "SELECT completed_at FROM completions WHERE habit_id = ? "
                "ORDER BY completed_at",
                (row["id"],),
            )
        ]
        return Habit(
            name=row["name"],
            task_specification=row["task_specification"],
            periodicity=row["periodicity"],
            created_at=_parse(row["created_at"]),
            completions=completions,
            habit_id=row["id"],
        )

    def get_habit(self, name: str) -> Optional[Habit]:
        """Return a single habit by name, or ``None`` if it does not exist."""
        row = self.conn.execute(
            "SELECT * FROM habits WHERE name = ?", (name,)
        ).fetchone()
        return self._row_to_habit(row) if row else None

    def get_all_habits(self) -> List[Habit]:
        """Return every stored habit, each with its completion history loaded."""
        rows = self.conn.execute("SELECT * FROM habits ORDER BY name").fetchall()
        return [self._row_to_habit(row) for row in rows]

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #
    def close(self) -> None:
        """Close the underlying database connection."""
        self.conn.close()

    def __enter__(self) -> "HabitDB":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
