# Help from AI (Claude) was used 
from functools import wraps
from cs50 import SQL
from flask import Flask, flash, jsonify, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///tasks.db")

CATEGORIES = ["Study", "Work", "Personal", "General"]


@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


def valid_color(color):
    if len(color) != 7 or color[0] != "#":
        return False
    hex_chars = "0123456789abcdefABCDEF"
    for ch in color[1:]:
        if ch not in hex_chars:
            return False
    return True


@app.template_filter("text_color")
def text_color(background_color):
    r = int(background_color[1:3], 16)
    g = int(background_color[3:5], 16)
    b = int(background_color[5:7], 16)

    avg = (r + g + b) / 3
    if avg > 140:
        return "#000000"
    return "#ffffff"


def apology(message, code=400):
    flash(message)
    return render_template("layout.html"), code


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function


def get_counts(user_id):
    active = db.execute(
        "SELECT COUNT(*) AS count FROM tasks WHERE user_id = ? AND is_done = 0",
        user_id,
    )[0]["count"]

    popped_today = db.execute(
        "SELECT COUNT(*) AS count FROM tasks WHERE user_id = ? AND is_done = 1 AND date(done_at) = date('now', 'localtime')",
        user_id,
    )[0]["count"]

    total_popped = db.execute(
        "SELECT COUNT(*) AS count FROM tasks WHERE user_id = ? AND is_done = 1",
        user_id,
    )[0]["count"]

    return {
        "active": active,
        "popped_today": popped_today,
        "total_popped": total_popped,
    }


@app.route("/")
@login_required
def index():
    user_id = session["user_id"]
    selected_category = request.args.get("category", "All")

    if selected_category in CATEGORIES:
        tasks = db.execute(
            "SELECT * FROM tasks WHERE user_id = ? AND is_done = 0 AND category = ? ORDER BY id",
            user_id, selected_category,
        )
    else:
        selected_category = "All"
        tasks = db.execute(
            "SELECT * FROM tasks WHERE user_id = ? AND is_done = 0 ORDER BY id",
            user_id,
        )

    return render_template(
        "index.html",
        tasks=tasks,
        counts=get_counts(user_id),
        selected_category=selected_category,
        categories=CATEGORIES,
    )


@app.route("/add", methods=["POST"])
@login_required
def add():
    title = request.form.get("title", "").strip()
    note = request.form.get("note", "").strip()
    category = request.form.get("category")
    color = request.form.get("color", "")

    if not title or len(title) > 60:
        return apology("title must be 1 to 60 characters")
    if len(note) > 300:
        return apology("note is too long")
    if category not in CATEGORIES or not valid_color(color):
        return apology("invalid category or color")

    db.execute(
        "INSERT INTO tasks (user_id, title, note, category, color) VALUES (?, ?, ?, ?, ?)",
        session["user_id"], title, note, category, color,
    )
    return redirect("/")


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
@login_required
def edit(task_id):
    rows = db.execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ? AND is_done = 0",
        task_id, session["user_id"],
    )
    if len(rows) != 1:
        return apology("task not found", 404)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        note = request.form.get("note", "").strip()
        category = request.form.get("category")
        color = request.form.get("color", "")

        if not title or len(title) > 60:
            return apology("title must be 1 to 60 characters")
        if len(note) > 300:
            return apology("note is too long")
        if category not in CATEGORIES or not valid_color(color):
            return apology("invalid category or color")

        db.execute(
            "UPDATE tasks SET title = ?, note = ?, category = ?, color = ? WHERE id = ? AND user_id = ?",
            title, note, category, color, task_id, session["user_id"],
        )
        return redirect("/")

    return render_template("edit.html", task=rows[0], categories=CATEGORIES)


@app.route("/pop/<int:task_id>", methods=["POST"])
@login_required
def pop(task_id):
    updated = db.execute(
        "UPDATE tasks SET is_done = 1, done_at = datetime('now', 'localtime') WHERE id = ? AND user_id = ? AND is_done = 0",
        task_id, session["user_id"],
    )
    if updated != 1:
        return jsonify({"error": "task not found"}), 404
    return jsonify(get_counts(session["user_id"]))


@app.route("/archive")
@login_required
def archive():
    tasks = db.execute(
        "SELECT * FROM tasks WHERE user_id = ? AND is_done = 1 ORDER BY done_at DESC, id DESC",
        session["user_id"],
    )
    return render_template("archive.html", tasks=tasks)


@app.route("/delete/<int:task_id>", methods=["POST"])
@login_required
def delete(task_id):
    deleted = db.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ? AND is_done = 1",
        task_id, session["user_id"],
    )
    if deleted != 1:
        return apology("task not found", 404)
    return redirect("/archive")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")

        if len(username) < 3 or len(username) > 30:
            return apology("username must be 3 to 30 characters")
        if len(password) < 8:
            return apology("password must be at least 8 characters")
        if password != confirmation:
            return apology("passwords do not match")

        try:
            user_id = db.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                username, generate_password_hash(password),
            )
        except ValueError:
            return apology("username already exists")

        session.clear()
        session["user_id"] = user_id
        session["username"] = username
        flash("Registered!")
        return redirect("/")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        if len(rows) != 1 or not check_password_hash(rows[0]["password_hash"], password):
            return apology("invalid username and/or password", 403)

        session["user_id"] = rows[0]["id"]
        session["username"] = rows[0]["username"]
        return redirect("/")

    return render_template("login.html")


@app.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return redirect("/login")
