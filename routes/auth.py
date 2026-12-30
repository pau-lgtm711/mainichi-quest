from functools import wraps

import sqlite3

from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db

bp = Blueprint("auth", __name__)

def login_required(view):
    """Send visitors who are not logged in to the login page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped_view

@bp.route("/register", methods=["GET", "POST"])
def register():
    """Create a new account."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")

        if not username.isalnum() or not 3 <= len(username) <= 20:
            flash("Username must be 3 to 20 letters or numbers.")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.")
        elif password != confirmation:
            flash("Passwords do not match.")
        else:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, generate_password_hash(password)),
                )
                db.commit()
            except sqlite3.IntegrityError:
                flash("That username is taken.")
            else:
                flash("Account created. Please log in.")
                return redirect(url_for("auth.login"))

    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    """Log an existing user in."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))
        flash("Wrong username or password.")

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    """Forget the current user."""
    session.clear()
    return redirect(url_for("home"))