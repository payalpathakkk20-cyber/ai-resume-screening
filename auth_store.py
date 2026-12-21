import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path


DEFAULT_USER_DB = Path(__file__).with_name(".streamlit") / "users.db"
_PASSWORD_ITERATIONS = 600_000
_DUMMY_SALT = b"\x00" * 16
_EMAIL_PATTERN = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")


def initialize_user_store(db_path=DEFAULT_USER_DB):
    database_path = Path(db_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY COLLATE NOCASE,
                full_name TEXT NOT NULL,
                salt BLOB NOT NULL,
                password_hash BLOB NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()


def create_account(email, full_name, password, db_path=DEFAULT_USER_DB):
    normalized_email = email.strip().casefold()
    normalized_name = full_name.strip()

    if not _EMAIL_PATTERN.fullmatch(normalized_email):
        raise ValueError("Enter a valid email address.")
    if not normalized_name:
        raise ValueError("Enter your name.")
    if len(password) < 8:
        raise ValueError("Use a password with at least 8 characters.")

    salt = secrets.token_bytes(16)
    password_hash = _hash_password(password, salt)
    initialize_user_store(db_path)

    try:
        with closing(sqlite3.connect(db_path)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO users (email, full_name, salt, password_hash)
                    VALUES (?, ?, ?, ?)
                    """,
                    (normalized_email, normalized_name, salt, password_hash),
                )
    except sqlite3.IntegrityError as error:
        raise ValueError(
            "An account with this email address already exists."
        ) from error

    return {"email": normalized_email, "full_name": normalized_name}


def authenticate_user(email, password, db_path=DEFAULT_USER_DB):
    normalized_email = email.strip().casefold()
    initialize_user_store(db_path)

    with closing(sqlite3.connect(db_path)) as connection:
        row = connection.execute(
            """
            SELECT email, full_name, salt, password_hash
            FROM users
            WHERE email = ?
            """,
            (normalized_email,),
        ).fetchone()

    salt = row[2] if row is not None else _DUMMY_SALT
    expected_hash = row[3] if row is not None else b"\x00" * 32
    actual_hash = _hash_password(password, salt)
    if row is None or not hmac.compare_digest(actual_hash, expected_hash):
        return None

    return {"email": row[0], "full_name": row[1]}


def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PASSWORD_ITERATIONS,
    )
