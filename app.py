from functools import wraps
from pathlib import Path
import os
import sqlite3

from flask import Flask, abort, jsonify, request, send_from_directory, session

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_FILE = "index (1).html"
DB_PATH = BASE_DIR / "exam_system.db"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "exam_system_secret_key_2024")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                user_type TEXT NOT NULL CHECK (user_type IN ('teacher', 'student'))
            );

            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question_text TEXT NOT NULL,
                option1 TEXT NOT NULL,
                option2 TEXT NOT NULL,
                option3 TEXT NOT NULL,
                option4 TEXT NOT NULL,
                correct_option INTEGER NOT NULL CHECK (correct_option BETWEEN 1 AND 4)
            );

            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                score INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
            """
        )

        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            conn.executemany(
                """
                INSERT INTO users (full_name, username, email, password, user_type)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    ("Mike Johnson", "mike", "mike@school.local", "testing", "teacher"),
                    ("Aman Singh", "aman", "aman@school.local", "testing", "student"),
                    ("Ram Kumar", "ram", "ram@school.local", "testing", "student"),
                    ("Sita Sharma", "sita", "sita@school.local", "testing", "student"),
                ],
            )

        question_count = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        if question_count == 0:
            conn.executemany(
                """
                INSERT INTO questions (
                    question_text, option1, option2, option3, option4, correct_option
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        "Which SQL command is used to retrieve data from a table?",
                        "GET",
                        "SELECT",
                        "FETCH",
                        "READ",
                        2,
                    ),
                    (
                        "What does DBMS stand for?",
                        "Data Backup Management System",
                        "Database Management System",
                        "Digital Base Mapping Service",
                        "Data Binary Memory Store",
                        2,
                    ),
                    (
                        "Which keyword removes duplicate rows from a query result?",
                        "DISTINCT",
                        "UNIQUE",
                        "FILTER",
                        "ONLY",
                        1,
                    ),
                    (
                        "Which normal form removes partial dependency?",
                        "1NF",
                        "2NF",
                        "3NF",
                        "BCNF",
                        2,
                    ),
                    (
                        "Which clause is used to filter grouped records?",
                        "WHERE",
                        "ORDER BY",
                        "GROUP FILTER",
                        "HAVING",
                        4,
                    ),
                ],
            )


def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_dicts(rows):
    return [dict(row) for row in rows]


def require_login(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            return jsonify({"success": False, "message": "Not logged in"}), 401
        return view(*args, **kwargs)

    return wrapped


def require_role(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = session.get("user")
            if not user:
                return jsonify({"success": False, "message": "Not logged in"}), 401
            if user.get("user_type") not in roles:
                return jsonify({"success": False, "message": "Access denied"}), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator


def frontend_response():
    return send_from_directory(BASE_DIR, FRONTEND_FILE)


@app.route("/")
def index():
    return frontend_response()


@app.route("/<path:path>")
def serve_frontend(path):
    if path.startswith("api/"):
        abort(404)
    asset_path = BASE_DIR / path
    if asset_path.exists() and asset_path.is_file():
        return send_from_directory(BASE_DIR, path)
    return frontend_response()


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    role = data.get("role", "").strip()

    if not username or not password or not role:
        return jsonify({"success": False, "message": "All fields required"}), 400

    with get_db() as conn:
        user = conn.execute(
            """
            SELECT id, full_name, username, email, user_type
            FROM users
            WHERE username = ? AND password = ? AND user_type = ?
            """,
            (username, password, role),
        ).fetchone()

    if not user:
        return jsonify({"success": False, "message": "Invalid credentials or role mismatch"}), 401

    session["user"] = row_to_dict(user)
    return jsonify({"success": True, "user": session["user"]})


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True})


@app.route("/api/me")
def me():
    user = session.get("user")
    if not user:
        return jsonify({"success": False}), 401
    return jsonify({"success": True, "user": user})


@app.route("/api/questions", methods=["GET"])
@require_role("teacher")
def get_questions():
    with get_db() as conn:
        questions = conn.execute(
            """
            SELECT id, question_text, option1, option2, option3, option4, correct_option
            FROM questions
            ORDER BY id
            """
        ).fetchall()
    return jsonify({"success": True, "questions": rows_to_dicts(questions)})


@app.route("/api/questions/quiz", methods=["GET"])
@require_role("student")
def get_quiz_questions():
    with get_db() as conn:
        questions = conn.execute(
            """
            SELECT id, question_text, option1, option2, option3, option4
            FROM questions
            ORDER BY id
            """
        ).fetchall()
    return jsonify({"success": True, "questions": rows_to_dicts(questions)})


@app.route("/api/questions", methods=["POST"])
@require_role("teacher")
def add_question():
    data = request.get_json(silent=True) or {}
    required = ["question_text", "option1", "option2", "option3", "option4", "correct_option"]
    if any(not str(data.get(field, "")).strip() for field in required):
        return jsonify({"success": False, "message": "All fields required"}), 400

    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO questions (question_text, option1, option2, option3, option4, correct_option)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                data["question_text"].strip(),
                data["option1"].strip(),
                data["option2"].strip(),
                data["option3"].strip(),
                data["option4"].strip(),
                int(data["correct_option"]),
            ),
        )
    return jsonify({"success": True, "id": cursor.lastrowid})


@app.route("/api/questions/<int:qid>", methods=["PUT"])
@require_role("teacher")
def update_question(qid):
    data = request.get_json(silent=True) or {}
    required = ["question_text", "option1", "option2", "option3", "option4", "correct_option"]
    if any(not str(data.get(field, "")).strip() for field in required):
        return jsonify({"success": False, "message": "All fields required"}), 400

    with get_db() as conn:
        cursor = conn.execute(
            """
            UPDATE questions
            SET question_text = ?, option1 = ?, option2 = ?, option3 = ?, option4 = ?, correct_option = ?
            WHERE id = ?
            """,
            (
                data["question_text"].strip(),
                data["option1"].strip(),
                data["option2"].strip(),
                data["option3"].strip(),
                data["option4"].strip(),
                int(data["correct_option"]),
                qid,
            ),
        )

    if cursor.rowcount == 0:
        return jsonify({"success": False, "message": "Question not found"}), 404
    return jsonify({"success": True})


@app.route("/api/questions/<int:qid>", methods=["DELETE"])
@require_role("teacher")
def delete_question(qid):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM questions WHERE id = ?", (qid,))
    if cursor.rowcount == 0:
        return jsonify({"success": False, "message": "Question not found"}), 404
    return jsonify({"success": True})


@app.route("/api/students", methods=["GET"])
@require_role("teacher")
def get_students():
    with get_db() as conn:
        students = conn.execute(
            """
            SELECT u.id, u.full_name, u.username, u.email, r.score
            FROM users u
            LEFT JOIN quiz_results r ON u.id = r.user_id
            WHERE u.user_type = 'student'
            ORDER BY u.id
            """
        ).fetchall()
    return jsonify({"success": True, "students": rows_to_dicts(students)})


@app.route("/api/students", methods=["POST"])
@require_role("teacher")
def add_student():
    data = request.get_json(silent=True) or {}
    required = ["full_name", "username", "email", "password"]
    if any(not str(data.get(field, "")).strip() for field in required):
        return jsonify({"success": False, "message": "All fields required"}), 400

    try:
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO users (full_name, username, email, password, user_type)
                VALUES (?, ?, ?, ?, 'student')
                """,
                (
                    data["full_name"].strip(),
                    data["username"].strip(),
                    data["email"].strip(),
                    data["password"].strip(),
                ),
            )
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Username or email already exists"}), 409

    return jsonify({"success": True})


@app.route("/api/students/<int:uid>", methods=["DELETE"])
@require_role("teacher")
def delete_student(uid):
    with get_db() as conn:
        conn.execute("DELETE FROM quiz_results WHERE user_id = ?", (uid,))
        cursor = conn.execute("DELETE FROM users WHERE id = ? AND user_type = 'student'", (uid,))
    if cursor.rowcount == 0:
        return jsonify({"success": False, "message": "Student not found"}), 404
    return jsonify({"success": True})


@app.route("/api/results/my", methods=["GET"])
@require_login
def my_results():
    user = session["user"]
    with get_db() as conn:
        results = conn.execute(
            "SELECT score FROM quiz_results WHERE user_id = ?",
            (user["id"],),
        ).fetchall()
    return jsonify({"success": True, "results": rows_to_dicts(results)})


@app.route("/api/results/all", methods=["GET"])
@require_role("teacher")
def all_results():
    with get_db() as conn:
        results = conn.execute(
            """
            SELECT u.full_name, u.username, u.email, r.score
            FROM quiz_results r
            JOIN users u ON r.user_id = u.id
            ORDER BY r.score DESC, u.full_name ASC
            """
        ).fetchall()
    return jsonify({"success": True, "results": rows_to_dicts(results)})


@app.route("/api/quiz/submit", methods=["POST"])
@require_role("student")
def submit_quiz():
    user = session["user"]
    data = request.get_json(silent=True) or {}
    answers = data.get("answers", {})
    terminated = bool(data.get("terminated", False))

    with get_db() as conn:
        questions = conn.execute("SELECT id, correct_option FROM questions ORDER BY id").fetchall()
        total_questions = len(questions)

        if terminated:
            final_score = 0
        else:
            final_score = 0
            for question in questions:
                user_answer = answers.get(str(question["id"]))
                if user_answer is not None and int(user_answer) == question["correct_option"]:
                    final_score += 1

        existing = conn.execute(
            "SELECT id FROM quiz_results WHERE user_id = ?",
            (user["id"],),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE quiz_results SET score = ? WHERE user_id = ?",
                (final_score, user["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO quiz_results (user_id, score) VALUES (?, ?)",
                (user["id"], final_score),
            )

    return jsonify({"success": True, "score": final_score, "total": total_questions})


@app.route("/api/profile/password", methods=["PUT"])
@require_login
def update_password():
    user = session["user"]
    data = request.get_json(silent=True) or {}
    password = data.get("password", "").strip()
    if not password:
        return jsonify({"success": False, "message": "Password is required"}), 400

    with get_db() as conn:
        conn.execute("UPDATE users SET password = ? WHERE id = ?", (password, user["id"]))

    return jsonify({"success": True})


init_db()


if __name__ == "__main__":
    app.run(debug=True, port=5000)
