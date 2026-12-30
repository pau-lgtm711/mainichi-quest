# AI assistance: initial setup written with help from Claude (Anthropic)
from flask import Flask

app = Flask(__name__)


@app.route("/")
def home():
    """Show a test message on the home page."""
    return "Mainichi Quest is running!"