"""Database utility module for the Online Quiz Management System."""

import os
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "quiz_system.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_db_connection():
    """Return a SQLite connection with row factory and foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize database schema and seed admin user if absent."""
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_PATH}")

    conn = get_db_connection()
    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
            conn.executescript(schema_file.read())

        # Seed default admin account
        admin_email = "admin@quiz.com"
        admin_password = generate_password_hash("admin123")
        conn.execute(
            """
            INSERT INTO users (name, email, password, role)
            VALUES (?, ?, ?, ?)
            """,
            ("Administrator", admin_email, admin_password, "admin"),
        )
        conn.commit()
    finally:
        conn.close()


def ensure_db_exists():
    """Create database if it does not yet exist."""
    if not os.path.exists(DB_PATH):
        init_db()
