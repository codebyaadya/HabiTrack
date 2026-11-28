"""Command-line interface for the habit tracker.

The CLI is built with `click <https://click.palletsprojects.com/>`_ and exposes
the create / delete / complete / list / analyse operations as subcommands. It
also offers an interactive ``menu`` command (a simple ``input()`` loop) for
users who prefer a guided experience.

Examples
--------
    python main.py seed                       # load the 5 predefined habits
    python main.py list                        # show all habits
    python main.py create                      # create a new habit (interactive)
    python main.py complete "Read 30 minutes"  # check a habit off now
    python main.py delete "Tidy apartment"     # remove a habit
    python main.py analyse longest             # longest streak overall
    python main.py menu                         # interactive menu
"""

from __future__ import annotations

import click

from habit_tracker import analytics
from habit_tracker.database import HabitDB
from habit_tracker.fixtures import seed_database
from habit_tracker.habit import Habit

DEFAULT_DB = "habits.db"


# ---------------------------------------------------------------------- #
# Root group
# ---------------------------------------------------------------------- #
@click.group(invoke_without_command=True)
@click.option("--db", "db_path", default=DEFAULT_DB, show_default=True,
              help="Path to the SQLite database file.")
@click.pass_context
def cli(ctx: click.Context, db_path: str) -> None:
    """A simple, backend-only habit tracker."""
    ctx.obj = HabitDB(db_path)
    # Running the bare program with no subcommand drops into the menu.
    if ctx.invoked_subcommand is None:
        ctx.invoke(menu)


# ---------------------------------------------------------------------- #
# Data management commands
# ---------------------------------------------------------------------- #
@cli.command()
@click.pass_obj
def seed(db: HabitDB) -> None:
    """Load the 5 predefined habits with 4 weeks of example data."""
    inserted = seed_database(db)
    click.echo(f"Seeded {inserted} predefined habit(s).")


@cli.command()
@click.option("--name", prompt="Habit name")
@click.option("--task", prompt="Task specification")
@click.option("--periodicity", prompt="Periodicity",
              type=click.Choice(Habit.VALID_PERIODICITIES))
@click.pass_obj
def create(db: HabitDB, name: str, task: str, periodicity: str) -> None:
    """Create a new habit."""
    try:
        db.add_habit(Habit(name, task, periodicity))
    except ValueError as exc:
        raise click.ClickException(str(exc))
    click.echo(f"Created {periodicity} habit {name!r}.")


@cli.command()
@click.argument("name")
@click.pass_obj
def delete(db: HabitDB, name: str) -> None:
    """Delete a habit by NAME."""
    if db.delete_habit(name):
        click.echo(f"Deleted habit {name!r}.")
    else:
        raise click.ClickException(f"No habit named {name!r}.")


@cli.command()
@click.argument("name")
@click.pass_obj
def complete(db: HabitDB, name: str) -> None:
    """Check the habit NAME off for right now."""
    try:
        when = db.complete_habit(name)
    except ValueError as exc:
        raise click.ClickException(str(exc))
    click.echo(f"Completed {name!r} at {when:%Y-%m-%d %H:%M}.")


@cli.command(name="list")
@click.pass_obj
def list_habits(db: HabitDB) -> None:
    """List all tracked habits with their current and longest streaks."""
    habits = db.get_all_habits()
    if not habits:
        click.echo("No habits yet. Run 'seed' or 'create' to add some.")
        return
    click.echo(f"{'NAME':<20}{'PERIOD':<10}{'CURRENT':<10}{'LONGEST':<10}")
    click.echo("-" * 50)
    for h in habits:
        click.echo(
            f"{h.name:<20}{h.periodicity:<10}"
            f"{h.current_streak():<10}{h.longest_streak():<10}"
        )


# ---------------------------------------------------------------------- #
# Analytics command
# ---------------------------------------------------------------------- #
@cli.command()
@click.argument(
    "what",
    type=click.Choice(["list", "daily", "weekly", "longest", "habit", "struggled"]),
)
@click.option("--name", default=None, help="Habit name (for 'habit').")
@click.pass_obj
def analyse(db: HabitDB, what: str, name: str | None) -> None:
    """Run an analytics query.

    WHAT is one of: list, daily, weekly, longest, habit, struggled.
    """
    habits = db.get_all_habits()

    if what == "list":
        click.echo("Tracked habits: " + ", ".join(analytics.list_all_habits(habits)))
    elif what in ("daily", "weekly"):
        names = analytics.habits_by_periodicity(habits, what)
        click.echo(f"{what.capitalize()} habits: " + ", ".join(names))
    elif what == "longest":
        click.echo(f"Longest streak across all habits: "
                   f"{analytics.longest_streak_all(habits)}")
    elif what == "habit":
        if not name:
            raise click.ClickException("Provide --name for 'habit'.")
        streak = analytics.longest_streak_for_habit(habits, name)
        click.echo(f"Longest streak for {name!r}: {streak}")
    elif what == "struggled":
        for n, breaks in analytics.struggle_report(habits):
            click.echo(f"{n:<20} {breaks} missed period(s)")


# ---------------------------------------------------------------------- #
# Interactive menu
# ---------------------------------------------------------------------- #
@cli.command()
@click.pass_obj
def menu(db: HabitDB) -> None:
    """Launch an interactive text menu."""
    actions = {
        "1": ("List habits", lambda: _menu_list(db)),
        "2": ("Create habit", lambda: _menu_create(db)),
        "3": ("Complete habit", lambda: _menu_complete(db)),
        "4": ("Delete habit", lambda: _menu_delete(db)),
        "5": ("Analytics", lambda: _menu_analytics(db)),
        "6": ("Seed example data", lambda: click.echo(
            f"Seeded {seed_database(db)} habit(s).")),
    }
    while True:
        click.echo("\n=== Habit Tracker ===")
        for key, (label, _) in actions.items():
            click.echo(f"  {key}. {label}")
        click.echo("  q. Quit")
        choice = click.prompt("Choose an option", default="q").strip().lower()
        if choice == "q":
            click.echo("Goodbye!")
            break
        action = actions.get(choice)
        if action:
            action[1]()
        else:
            click.echo("Unknown option.")


def _menu_list(db: HabitDB) -> None:
    habits = db.get_all_habits()
    if not habits:
        click.echo("No habits yet.")
        return
    for h in habits:
        click.echo(f"- {h.name} ({h.periodicity}) "
                   f"current={h.current_streak()} longest={h.longest_streak()}")


def _menu_create(db: HabitDB) -> None:
    name = click.prompt("Name")
    task = click.prompt("Task specification")
    periodicity = click.prompt("Periodicity",
                               type=click.Choice(Habit.VALID_PERIODICITIES))
    try:
        db.add_habit(Habit(name, task, periodicity))
        click.echo(f"Created {name!r}.")
    except ValueError as exc:
        click.echo(f"Error: {exc}")


def _menu_complete(db: HabitDB) -> None:
    name = click.prompt("Habit to complete")
    try:
        when = db.complete_habit(name)
        click.echo(f"Completed at {when:%Y-%m-%d %H:%M}.")
    except ValueError as exc:
        click.echo(f"Error: {exc}")


def _menu_delete(db: HabitDB) -> None:
    name = click.prompt("Habit to delete")
    click.echo("Deleted." if db.delete_habit(name) else "No such habit.")


def _menu_analytics(db: HabitDB) -> None:
    habits = db.get_all_habits()
    click.echo("All habits: " + ", ".join(analytics.list_all_habits(habits)))
    click.echo("Daily: " + ", ".join(analytics.habits_by_periodicity(habits, "daily")))
    click.echo("Weekly: " + ", ".join(analytics.habits_by_periodicity(habits, "weekly")))
    click.echo(f"Longest streak overall: {analytics.longest_streak_all(habits)}")
    worst = analytics.most_struggled(habits)
    if worst:
        click.echo(f"Most struggled with: {worst}")


if __name__ == "__main__":
    cli()
