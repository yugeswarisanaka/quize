"""Flask app for Online Quiz Management System."""

from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import ensure_db_exists, get_db_connection

app = Flask(__name__)
app.config["SECRET_KEY"] = "replace-with-a-strong-secret-key"

ensure_db_exists()


def login_required(role=None):
    """Decorator to enforce authenticated access with optional role validation."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            user_id = session.get("user_id")
            user_role = session.get("role")

            if not user_id:
                flash("Please log in to continue.", "error")
                return redirect(url_for("login"))

            if role and user_role != role:
                flash("You are not authorized to access this page.", "error")
                return redirect(url_for("login"))

            return view_func(*args, **kwargs)

        return wrapped_view

    return decorator


@app.route("/")
def index():
    """Redirect users to proper landing page."""
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    """Handle student self-registration."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if len(name) < 2:
            flash("Name must be at least 2 characters.", "error")
            return render_template("register.html")

        if "@" not in email or len(email) < 6:
            flash("Please enter a valid email.", "error")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("register.html")

        conn = get_db_connection()
        try:
            existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                flash("Email is already registered.", "error")
                return render_template("register.html")

            conn.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                (name, email, generate_password_hash(password), "student"),
            )
            conn.commit()
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Handle login for both admin and student users."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()
        try:
            user = conn.execute(
                "SELECT id, name, email, password, role FROM users WHERE email = ?",
                (email,),
            ).fetchone()
        finally:
            conn.close()

        if not user or not check_password_hash(user["password"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["role"] = user["role"]

        flash("Login successful.", "success")
        if user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("student_dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Clear active session."""
    session.clear()
    flash("You have logged out.", "success")
    return redirect(url_for("login"))


@app.route("/admin/dashboard")
@login_required(role="admin")
def admin_dashboard():
    """Show admin metrics and quiz list."""
    conn = get_db_connection()
    try:
        quizzes = conn.execute(
            "SELECT id, title, description, time_limit FROM quizzes ORDER BY id DESC"
        ).fetchall()
        student_count = conn.execute(
            "SELECT COUNT(*) AS count FROM users WHERE role = 'student'"
        ).fetchone()["count"]
        result_count = conn.execute("SELECT COUNT(*) AS count FROM results").fetchone()["count"]
    finally:
        conn.close()

    return render_template(
        "admin_dashboard.html",
        quizzes=quizzes,
        student_count=student_count,
        result_count=result_count,
    )


@app.route("/admin/quiz/create", methods=["GET", "POST"])
@login_required(role="admin")
def create_quiz():
    """Create a quiz record."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        time_limit = request.form.get("time_limit", "").strip()

        if not title or not description:
            flash("Title and description are required.", "error")
            return render_template("create_quiz.html")

        if not time_limit.isdigit() or int(time_limit) <= 0:
            flash("Time limit must be a positive integer.", "error")
            return render_template("create_quiz.html")

        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO quizzes (title, description, time_limit) VALUES (?, ?, ?)",
                (title, description, int(time_limit)),
            )
            conn.commit()
        finally:
            conn.close()

        flash("Quiz created successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("create_quiz.html")


@app.route("/admin/quiz/<int:quiz_id>/questions", methods=["GET", "POST"])
@login_required(role="admin")
def add_question(quiz_id):
    """Add MCQ questions to a specific quiz."""
    conn = get_db_connection()
    try:
        quiz = conn.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
        if not quiz:
            flash("Quiz not found.", "error")
            return redirect(url_for("admin_dashboard"))

        if request.method == "POST":
            question = request.form.get("question", "").strip()
            option_a = request.form.get("option_a", "").strip()
            option_b = request.form.get("option_b", "").strip()
            option_c = request.form.get("option_c", "").strip()
            option_d = request.form.get("option_d", "").strip()
            correct_option = request.form.get("correct_option", "").strip().upper()

            if not all([question, option_a, option_b, option_c, option_d]):
                flash("All question fields are required.", "error")
            elif correct_option not in {"A", "B", "C", "D"}:
                flash("Correct option must be one of A, B, C, D.", "error")
            else:
                conn.execute(
                    """
                    INSERT INTO questions (
                        quiz_id, question, option_a, option_b, option_c, option_d, correct_option
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (quiz_id, question, option_a, option_b, option_c, option_d, correct_option),
                )
                conn.commit()
                flash("Question added.", "success")
                return redirect(url_for("add_question", quiz_id=quiz_id))

        questions = conn.execute(
            "SELECT * FROM questions WHERE quiz_id = ? ORDER BY id ASC", (quiz_id,)
        ).fetchall()
    finally:
        conn.close()

    return render_template("add_question.html", quiz=quiz, questions=questions)


@app.route("/admin/quiz/<int:quiz_id>/edit", methods=["GET", "POST"])
@login_required(role="admin")
def edit_quiz(quiz_id):
    """Edit quiz metadata."""
    conn = get_db_connection()
    try:
        quiz = conn.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
        if not quiz:
            flash("Quiz not found.", "error")
            return redirect(url_for("admin_dashboard"))

        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            time_limit = request.form.get("time_limit", "").strip()

            if not title or not description:
                flash("Title and description are required.", "error")
                return render_template("create_quiz.html", quiz=quiz, is_edit=True)

            if not time_limit.isdigit() or int(time_limit) <= 0:
                flash("Time limit must be a positive integer.", "error")
                return render_template("create_quiz.html", quiz=quiz, is_edit=True)

            conn.execute(
                "UPDATE quizzes SET title = ?, description = ?, time_limit = ? WHERE id = ?",
                (title, description, int(time_limit), quiz_id),
            )
            conn.commit()
            flash("Quiz updated successfully.", "success")
            return redirect(url_for("admin_dashboard"))
    finally:
        conn.close()

    return render_template("create_quiz.html", quiz=quiz, is_edit=True)


@app.route("/admin/quiz/<int:quiz_id>/delete", methods=["POST"])
@login_required(role="admin")
def delete_quiz(quiz_id):
    """Delete quiz and dependent rows via cascade."""
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM quizzes WHERE id = ?", (quiz_id,))
        conn.commit()
    finally:
        conn.close()

    flash("Quiz deleted.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/students")
@login_required(role="admin")
def view_students():
    """List all registered students."""
    conn = get_db_connection()
    try:
        students = conn.execute(
            "SELECT id, name, email FROM users WHERE role = 'student' ORDER BY id DESC"
        ).fetchall()
    finally:
        conn.close()

    return render_template("students.html", students=students)


@app.route("/admin/results")
@login_required(role="admin")
def view_results():
    """List quiz attempts for all students."""
    conn = get_db_connection()
    try:
        results = conn.execute(
            """
            SELECT
                r.id,
                u.name AS student_name,
                u.email AS student_email,
                q.title AS quiz_title,
                r.score,
                r.total,
                r.timestamp
            FROM results r
            JOIN users u ON u.id = r.user_id
            JOIN quizzes q ON q.id = r.quiz_id
            ORDER BY r.timestamp DESC
            """
        ).fetchall()
    finally:
        conn.close()

    return render_template("results.html", results=results)


@app.route("/student/dashboard")
@login_required(role="student")
def student_dashboard():
    """Show student dashboard with available quizzes and past attempts."""
    user_id = session["user_id"]
    conn = get_db_connection()
    try:
        quizzes = conn.execute(
            "SELECT id, title, description, time_limit FROM quizzes ORDER BY id DESC"
        ).fetchall()
        my_results = conn.execute(
            """
            SELECT r.id, q.title, r.score, r.total, r.timestamp
            FROM results r
            JOIN quizzes q ON q.id = r.quiz_id
            WHERE r.user_id = ?
            ORDER BY r.timestamp DESC
            """,
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    return render_template("student_dashboard.html", quizzes=quizzes, my_results=my_results)


@app.route("/student/quiz/<int:quiz_id>", methods=["GET", "POST"])
@login_required(role="student")
def take_quiz(quiz_id):
    """Display quiz questions and evaluate answers upon submission."""
    user_id = session["user_id"]

    conn = get_db_connection()
    try:
        quiz = conn.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
        questions = conn.execute(
            "SELECT * FROM questions WHERE quiz_id = ? ORDER BY id ASC", (quiz_id,)
        ).fetchall()

        if not quiz or not questions:
            flash("Quiz unavailable or has no questions.", "error")
            return redirect(url_for("student_dashboard"))

        if request.method == "POST":
            correct_count = 0
            for q in questions:
                selected = request.form.get(f"question_{q['id']}", "").strip().upper()
                if selected == q["correct_option"]:
                    correct_count += 1

            total = len(questions)
            conn.execute(
                "INSERT INTO results (user_id, quiz_id, score, total) VALUES (?, ?, ?, ?)",
                (user_id, quiz_id, correct_count, total),
            )
            conn.commit()

            result_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            return redirect(url_for("result_page", result_id=result_id))
    finally:
        conn.close()

    return render_template("quiz.html", quiz=quiz, questions=questions)


@app.route("/student/result/<int:result_id>")
@login_required(role="student")
def result_page(result_id):
    """Show result breakdown for a completed attempt."""
    user_id = session["user_id"]
    conn = get_db_connection()
    try:
        result = conn.execute(
            """
            SELECT r.id, r.score, r.total, r.timestamp, q.title AS quiz_title
            FROM results r
            JOIN quizzes q ON q.id = r.quiz_id
            WHERE r.id = ? AND r.user_id = ?
            """,
            (result_id, user_id),
        ).fetchone()
    finally:
        conn.close()

    if not result:
        flash("Result not found.", "error")
        return redirect(url_for("student_dashboard"))

    wrong_answers = result["total"] - result["score"]
    percentage = round((result["score"] / result["total"]) * 100, 2) if result["total"] else 0

    return render_template(
        "result.html",
        result=result,
        wrong_answers=wrong_answers,
        percentage=percentage,
    )


if __name__ == "__main__":
    app.run(debug=True)
