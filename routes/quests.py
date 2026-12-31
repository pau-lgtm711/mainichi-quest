import sqlite3

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from db import get_db

from game import XP_BY_DIFFICULTY, level_info, streak_length, today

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


def get_total_xp():
    """Return the current user's total XP."""
    return get_db().execute(
        """SELECT COALESCE(SUM(quest_completions.xp_earned), 0)
           FROM quest_completions
           JOIN quests ON quests.id = quest_completions.quest_id
           WHERE quests.user_id = ?""",
        (session["user_id"],),
    ).fetchone()[0]


def get_today_quests():
    """Return daily quests, unfinished ones and today's completions."""
    return get_db().execute(
        """SELECT title,
               EXISTS (SELECT 1 FROM quest_completions
                       WHERE quest_id = quests.id AND completed_on = ?) AS done_today
           FROM quests
           WHERE user_id = ? AND is_active = 1
             AND (quest_type = 'daily'
                  OR done_today
                  OR NOT EXISTS (SELECT 1 FROM quest_completions
                                 WHERE quest_id = quests.id))
           ORDER BY done_today, id DESC""",
        (today(), session["user_id"]),
    ).fetchall()

@bp.route("/")
@login_required
def index():
    """List active quests with the user's XP and level."""
    db = get_db()
    quests = db.execute(
        """SELECT quests.*,
               EXISTS (SELECT 1 FROM quest_completions
                       WHERE quest_id = quests.id AND completed_on = ?) AS done_today,
               EXISTS (SELECT 1 FROM quest_completions
                       WHERE quest_id = quests.id) AS done_ever
           FROM quests
           WHERE user_id = ? AND is_active = 1
           ORDER BY id DESC""",
        (today(), session["user_id"]),
    ).fetchall()
    total_xp = get_total_xp()
    return render_template("quests.html", quests=quests, total_xp=total_xp,
                           stats=level_info(total_xp))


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


@bp.route("/<int:quest_id>/complete", methods=["POST"])
@login_required
def complete(quest_id):
    """Record a completion and award XP."""
    quest = get_quest(quest_id)
    db = get_db()
    earlier = db.execute(
        "SELECT 1 FROM quest_completions WHERE quest_id = ?", (quest_id,)
    ).fetchone()

    if quest["quest_type"] == "once" and earlier:
        flash("That quest is already completed.")
    else:
        xp = XP_BY_DIFFICULTY[quest["difficulty"]]
        try:
            db.execute(
                """INSERT INTO quest_completions
                   (quest_id, completed_on, xp_earned) VALUES (?, ?, ?)""",
                (quest_id, today(), xp),
            )
            db.commit()
            flash(f"Quest complete! +{xp} XP")
        except sqlite3.IntegrityError:
            flash("You already completed that quest today.")
    return redirect(url_for("quests.index"))


@bp.route("/<int:quest_id>/undo", methods=["POST"])
@login_required
def undo(quest_id):
    """Remove today's completion."""
    get_quest(quest_id)
    db = get_db()
    db.execute(
        "DELETE FROM quest_completions WHERE quest_id = ? AND completed_on = ?",
        (quest_id, today()),
    )
    db.commit()
    return redirect(url_for("quests.index"))

def get_streak():
    """Return the current user's streak."""
    rows = get_db().execute(
        """SELECT completed_on FROM quest_completions
           JOIN quests ON quests.id = quest_completions.quest_id
           WHERE quests.user_id = ?""",
        (session["user_id"],),
    ).fetchall()
    return streak_length([row["completed_on"] for row in rows], today())


@bp.route("/history")
@login_required
def history():
    """List the 50 most recent completions."""
    rows = get_db().execute(
        """SELECT quests.title, completed_on, xp_earned
           FROM quest_completions
           JOIN quests ON quests.id = quest_completions.quest_id
           WHERE quests.user_id = ?
           ORDER BY completed_on DESC, quest_completions.id DESC
           LIMIT 50""",
        (session["user_id"],),
    ).fetchall()
    return render_template("history.html", rows=rows)