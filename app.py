import os
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    send_from_directory,
    session,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename


# =========================================================
# FLASK CONFIGURATION
# =========================================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "fylvo-development-secret-change-this"
)

BASE_DIR = os.path.abspath(
    os.path.dirname(__file__)
)

DATABASE = os.path.join(
    BASE_DIR,
    "fylvo.db"
)

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "uploads"
)

MAX_FILE_SIZE = 50 * 1024 * 1024

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE


# =========================================================
# DATABASE
# =========================================================

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


# =========================================================
# INITIALIZE DATABASE
# =========================================================

def init_db():
    connection = get_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            user_id INTEGER,
            FOREIGN KEY (user_id)
                REFERENCES users(id)
        )
    """)

    connection.commit()
    connection.close()


# =========================================================
# CLEANUP EXPIRED FILES
# =========================================================

def cleanup_expired_files():
    connection = get_db()

    files = connection.execute("""
        SELECT id, filename, expires_at
        FROM files
    """).fetchall()

    now = datetime.now(timezone.utc)

    for file in files:
        try:
            expires_at = datetime.fromisoformat(
                file["expires_at"]
            )

            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(
                    tzinfo=timezone.utc
                )

            if expires_at <= now:
                file_path = os.path.join(
                    UPLOAD_FOLDER,
                    file["filename"]
                )

                if os.path.exists(file_path):
                    os.remove(file_path)

                connection.execute(
                    """
                    DELETE FROM files
                    WHERE id = ?
                    """,
                    (file["id"],)
                )

        except (ValueError, TypeError):
            continue

    connection.commit()
    connection.close()


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():
    cleanup_expired_files()

    return render_template(
        "index.html"
    )


# =========================================================
# REGISTER
# =========================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if session.get("user_id"):
        return redirect(
            url_for("dashboard")
        )

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if not username or not email or not password:
            flash(
                "Please fill in all fields.",
                "error"
            )

            return render_template(
                "register.html"
            )

        if len(username) < 3:
            flash(
                "Username must be at least 3 characters.",
                "error"
            )

            return render_template(
                "register.html"
            )

        if len(password) < 6:
            flash(
                "Password must be at least 6 characters.",
                "error"
            )

            return render_template(
                "register.html"
            )

        if password != confirm_password:
            flash(
                "Passwords do not match.",
                "error"
            )

            return render_template(
                "register.html"
            )

        connection = get_db()

        existing_user = connection.execute(
            """
            SELECT id
            FROM users
            WHERE username = ?
               OR email = ?
            """,
            (
                username,
                email
            )
        ).fetchone()

        if existing_user:
            connection.close()

            flash(
                "Username or email is already registered.",
                "error"
            )

            return render_template(
                "register.html"
            )

        hashed_password = generate_password_hash(
            password
        )

        connection.execute(
            """
            INSERT INTO users
            (
                username,
                email,
                password
            )
            VALUES (?, ?, ?)
            """,
            (
                username,
                email,
                hashed_password
            )
        )

        connection.commit()
        connection.close()

        flash(
            "Account created successfully.",
            "success"
        )

        return redirect(
            url_for("login")
        )

    return render_template(
        "register.html"
    )


# =========================================================
# LOGIN
# =========================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if session.get("user_id"):
        return redirect(
            url_for("dashboard")
        )

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        connection = get_db()

        user = connection.execute(
            """
            SELECT
                id,
                username,
                email,
                password
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        connection.close()

        if user is not None:

            password_matches = check_password_hash(
                user["password"],
                password
            )

            if password_matches:

                session.clear()

                session["user_id"] = user["id"]
                session["username"] = user["username"]

                return redirect(
                    url_for("dashboard")
                )

        flash(
            "Invalid email or password.",
            "error"
        )

    return render_template(
        "login.html"
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("home")
    )


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    if not session.get("user_id"):

        flash(
            "Please log in to access your dashboard.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    cleanup_expired_files()

    connection = get_db()

    files = connection.execute(
        """
        SELECT
            id,
            filename,
            expires_at,
            uploaded_at
        FROM files
        WHERE user_id = ?
        ORDER BY uploaded_at DESC
        """,
        (
            session["user_id"],
        )
    ).fetchall()

    connection.close()

    return render_template(
        "dashboard.html",
        files=files,
        username=session.get("username")
    )


# =========================================================
# UPLOAD
# =========================================================

@app.route(
    "/upload",
    methods=["POST"]
)
def upload_file():

    if not session.get("user_id"):

        flash(
            "Please log in before uploading.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    if "file" not in request.files:

        flash(
            "No file was selected.",
            "error"
        )

        return redirect(
            url_for("home")
        )

    file = request.files["file"]

    if file.filename == "":

        flash(
            "Please select a file.",
            "error"
        )

        return redirect(
            url_for("home")
        )

    original_filename = secure_filename(
        file.filename
    )

    if not original_filename:

        flash(
            "Invalid file name.",
            "error"
        )

        return redirect(
            url_for("home")
        )

    # =====================================================
    # EXPIRATION
    # =====================================================

    expiration = request.form.get(
        "expiration",
        "24h"
    )

    now = datetime.now(timezone.utc)

    if expiration == "1h":

        expires_at = (
            now + timedelta(hours=1)
        )

    elif expiration == "6h":

        expires_at = (
            now + timedelta(hours=6)
        )

    elif expiration == "12h":

        expires_at = (
            now + timedelta(hours=12)
        )

    elif expiration == "24h":

        expires_at = (
            now + timedelta(hours=24)
        )

    elif expiration == "7d":

        expires_at = (
            now + timedelta(days=7)
        )

    else:

        expires_at = (
            now + timedelta(hours=24)
        )

    # =====================================================
    # CREATE UNIQUE ID
    # =====================================================

    file_id = str(
        uuid.uuid4()
    )

    stored_filename = (
        file_id
        + "_"
        + original_filename
    )

    os.makedirs(
        UPLOAD_FOLDER,
        exist_ok=True
    )

    file_path = os.path.join(
        UPLOAD_FOLDER,
        stored_filename
    )

    # =====================================================
    # SAVE FILE
    # =====================================================

    file.save(
        file_path
    )

    # =====================================================
    # SAVE DATABASE RECORD
    # =====================================================

    connection = get_db()

    connection.execute(
        """
        INSERT INTO files
        (
            id,
            filename,
            expires_at,
            uploaded_at,
            user_id
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            file_id,
            stored_filename,
            expires_at.isoformat(),
            now.isoformat(),
            session["user_id"]
        )
    )

    connection.commit()
    connection.close()

    return redirect(
        url_for(
            "upload_success",
            file_id=file_id
        )
    )


# =========================================================
# UPLOAD SUCCESS
# =========================================================

@app.route(
    "/upload-success/<file_id>"
)
def upload_success(file_id):

    connection = get_db()

    file = connection.execute(
        """
        SELECT
            id,
            filename,
            expires_at,
            uploaded_at
        FROM files
        WHERE id = ?
        """,
        (file_id,)
    ).fetchone()

    connection.close()

    if file is None:

        return render_template(
            "error.html",
            title="File not found",
            message="This upload could not be found.",
            error_code="404"
        ), 404

    share_link = url_for(
        "share_file",
        file_id=file_id,
        _external=True
    )

    # =====================================================
    # CALCULATE EXPIRATION TEXT
    # =====================================================

    try:

        expires_at = datetime.fromisoformat(
            file["expires_at"]
        )

        if expires_at.tzinfo is None:

            expires_at = expires_at.replace(
                tzinfo=timezone.utc
            )

        remaining = (
            expires_at
            - datetime.now(timezone.utc)
        )

        total_seconds = int(
            remaining.total_seconds()
        )

        if total_seconds <= 0:

            expiration_text = "expired"

        elif total_seconds < 3600:

            minutes = max(
                1,
                total_seconds // 60
            )

            expiration_text = (
                f"{minutes} minute"
                + (
                    "s"
                    if minutes != 1
                    else ""
                )
            )

        elif total_seconds < 86400:

            hours = total_seconds // 3600

            expiration_text = (
                f"{hours} hour"
                + (
                    "s"
                    if hours != 1
                    else ""
                )
            )

        else:

            days = total_seconds // 86400

            expiration_text = (
                f"{days} day"
                + (
                    "s"
                    if days != 1
                    else ""
                )
            )

    except (
        ValueError,
        TypeError
    ):

        expiration_text = "24 hours"

    return render_template(
        "upload_success.html",
        filename=file["filename"],
        share_link=share_link,
        expiration_text=expiration_text
    )



# =========================================================
# SHARE
# =========================================================

@app.route("/share/<file_id>")
def share_file(file_id):

    cleanup_expired_files()

    connection = get_db()

    file = connection.execute(
        """
        SELECT
            id,
            filename,
            expires_at,
            uploaded_at
        FROM files
        WHERE id = ?
        """,
        (file_id,)
    ).fetchone()

    connection.close()

    if file is None:
        return render_template(
            "error.html",
            title="File unavailable",
            message="This file does not exist or has expired.",
            error_code="404"
        ), 404

    try:
        expires_at = datetime.fromisoformat(
            file["expires_at"]
        )

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(
                tzinfo=timezone.utc
            )

        if expires_at <= datetime.now(timezone.utc):
            return render_template(
                "expired.html",
                file=file
            ), 410

    except (ValueError, TypeError):
        pass

    return render_template(
        "share.html",
        file=file,
        file_id=file_id
    )

    return render_template(
    "share.html",
    file=file,
    file_id=file["id"],
    filename=file["filename"]
)



# =========================================================
# DOWNLOAD
# =========================================================

@app.route(
    "/download/<file_id>"
)
def download_file(file_id):

    cleanup_expired_files()

    connection = get_db()

    file = connection.execute(
        """
        SELECT
            id,
            filename,
            expires_at
        FROM files
        WHERE id = ?
        """,
        (file_id,)
    ).fetchone()

    connection.close()

    if file is None:

        return render_template(
            "error.html",
            title="File unavailable",
            message="This file does not exist or has expired.",
            error_code="404"
        ), 404

    try:

        expires_at = datetime.fromisoformat(
            file["expires_at"]
        )

        if expires_at.tzinfo is None:

            expires_at = expires_at.replace(
                tzinfo=timezone.utc
            )

        if expires_at <= datetime.now(
            timezone.utc
        ):

            return render_template(
                "expired.html",
                file=file
            ), 410

    except (
        ValueError,
        TypeError
    ):

        pass

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        file["filename"],
        as_attachment=True
    )


# =========================================================
# DELETE
# =========================================================

@app.route(
    "/delete/<file_id>",
    methods=["POST"]
)
def delete_file(file_id):

    if not session.get("user_id"):

        return redirect(
            url_for("login")
        )

    connection = get_db()

    file = connection.execute(
        """
        SELECT
            id,
            filename
        FROM files
        WHERE id = ?
          AND user_id = ?
        """,
        (
            file_id,
            session["user_id"]
        )
    ).fetchone()

    if file is None:

        connection.close()

        flash(
            "File not found.",
            "error"
        )

        return redirect(
            url_for("dashboard")
        )

    file_path = os.path.join(
        UPLOAD_FOLDER,
        file["filename"]
    )

    if os.path.exists(file_path):

        os.remove(file_path)

    connection.execute(
        """
        DELETE FROM files
        WHERE id = ?
          AND user_id = ?
        """,
        (
            file_id,
            session["user_id"]
        )
    )

    connection.commit()
    connection.close()

    flash(
        "File deleted successfully.",
        "success"
    )

    return redirect(
        url_for("dashboard")
    )


# =========================================================
# ERROR HANDLERS
# =========================================================

@app.errorhandler(413)
def file_too_large(error):

    return render_template(
        "error.html",
        title="File too large",
        message="Your file is larger than the 50 MB limit.",
        error_code="413"
    ), 413


@app.errorhandler(404)
def page_not_found(error):

    return render_template(
        "error.html",
        title="Page not found",
        message="The page you're looking for doesn't exist.",
        error_code="404"
    ), 404


@app.errorhandler(500)
def internal_error(error):

    return render_template(
        "error.html",
        title="Something went wrong",
        message="FYLVO encountered an unexpected problem. Please try again.",
        error_code="500"
    ), 500


# =========================================================
# START FYLVO
# =========================================================

if __name__ == "__main__":

    os.makedirs(
        UPLOAD_FOLDER,
        exist_ok=True
    )

    init_db()

    cleanup_expired_files()

    app.run(
        debug=True
    )