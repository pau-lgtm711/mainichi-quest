# AI assistance: written with help from Claude (Anthropic)
import sqlite3

import click
from flask import current_app, g


def get_db():
    """Return one database connection for the current request."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    """Close the connection, if one was opened."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


@click.command("init-db")
def init_db_command():
    """Create any missing tables."""
    with current_app.open_resource("schema.sql") as file:
        get_db().executescript(file.read().decode("utf-8"))
    click.echo("Database initialized.")


def init_app(app):
    """Connect the database functions to the Flask app."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)