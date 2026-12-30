from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from db import get_db
from routes.auth import login_required

bp = Blueprint("quests", __name__, url_prefix="/quests")


def read_quest_form():
    """Return the cleaned form values and an error message, if any."""
    data = {
        "title": request.form.get("title", "").strip(),
        "description": request.form.get("description", "").strip(),
        "quest_type": request.form.get("quest_type", ""),
        "difficulty": request.form.get("difficulty", ""),
    }
    error = None
    if not 1 <= len(data["title"]) <= 100:
        error = "Title must be 1 to 100 characters."
    elif len(data["description"]) > 500:
        error = "Description must be 500 characters or fewer."
    elif data["quest_type"] not in ("once", "daily"):
        error = "Choose a valid quest type."
    elif data["difficulty"] not in ("easy", "medium", "hard"):
        error = "Choose a valid difficulty."
    return data, error


def get_quest(quest_id):
    """Return the current user's active quest, or show a 404 page."""
    quest = get_db().execute(
        "SELECT * FROM quests WHERE id = ? AND user_id = ? AND is_active = 1",
        (quest_id, session["user_id"]),
    ).fetchone()
    if quest is None:
        abort(404)
    return quest


@bp.route("/")
@login_required
def index():
    """List the user's active quests."""
    quests = get_db().execute(
        "SELECT * FROM quests WHERE user_id = ? AND is_active = 1 ORDER BY id DESC",
        (session["user_id"],),
    ).fetchall()
    return render_template("quests.html", quests=quests)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    """Add a new quest."""
    data = {}
    if request.method == "POST":
        data, error = read_quest_form()
        if error:
            flash(error)
        else:
            db = get_db()
            db.execute(
                """INSERT INTO quests
                   (user_id, title, description, quest_type, difficulty)
                   VALUES (?, ?, ?, ?, ?)""",
                (session["user_id"], data["title"], data["description"],
                 data["quest_type"], data["difficulty"]),
            )
            db.commit()
            flash("Quest created.")
            return redirect(url_for("quests.index"))
    return render_template("quest_form.html", quest=data, heading="New quest")


@bp.route("/<int:quest_id>/edit", methods=["GET", "POST"])
@login_required
def edit(quest_id):
    """Change an existing quest."""
    quest = get_quest(quest_id)
    if request.method == "POST":
        quest, error = read_quest_form()
        if error:
            flash(error)
        else:
            db = get_db()
            db.execute(
                """UPDATE quests
                   SET title = ?, description = ?, quest_type = ?, difficulty = ?
                   WHERE id = ? AND user_id = ?""",
                (quest["title"], quest["description"], quest["quest_type"],
                 quest["difficulty"], quest_id, session["user_id"]),
            )
            db.commit()
            flash("Quest updated.")
            return redirect(url_for("quests.index"))
    return render_template("quest_form.html", quest=quest, heading="Edit quest")


@bp.route("/<int:quest_id>/archive", methods=["POST"])
@login_required
def archive(quest_id):
    """Hide a quest without deleting it."""
    get_quest(quest_id)
    db = get_db()
    db.execute(
        "UPDATE quests SET is_active = 0 WHERE id = ? AND user_id = ?",
        (quest_id, session["user_id"]),
    )
    db.commit()
    flash("Quest archived.")
    return redirect(url_for("quests.index"))