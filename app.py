import os
import secrets

from flask import Flask, abort, render_template, request, session

import db
from routes.auth import bp as auth_bp
from game import level_info
from routes.quests import (bp as quests_bp, get_streak, get_today_quests,
                           get_total_xp)
app = Flask(__name__)
app.config["DATABASE"] = os.path.join(app.instance_path, "mainichi.db")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
os.makedirs(app.instance_path, exist_ok=True)


def load_secret_key():
    """Read the secret key, creating it on the first run."""
    path = os.path.join(app.instance_path, "secret_key")
    if not os.path.exists(path):
        with open(path, "w") as file:
            file.write(secrets.token_hex(32))
    with open(path) as file:
        return file.read()


app.config["SECRET_KEY"] = load_secret_key()
db.init_app(app)
app.register_blueprint(auth_bp)
app.register_blueprint(quests_bp)


@app.before_request
def check_csrf():
    """Reject any form submission without the correct token."""
    if request.method == "POST":
        sent = request.form.get("csrf_token", "")
        saved = session.get("csrf_token", "")
        if not saved or not secrets.compare_digest(sent.encode(), saved.encode()):
            abort(400)


@app.context_processor
def add_csrf_token():
    """Let templates call csrf_token()."""
    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        return session["csrf_token"]
    return {"csrf_token": csrf_token}


@app.route("/")
def home():
    """Show the dashboard, or the welcome page to visitors."""
    if "user_id" not in session:
        return render_template("index.html")

    total_xp = get_total_xp()
    quests = get_today_quests()
    done = sum(quest["done_today"] for quest in quests)
    return render_template("dashboard.html", quests=quests, done=done,
                           total_xp=total_xp, stats=level_info(total_xp),
                           streak=get_streak())