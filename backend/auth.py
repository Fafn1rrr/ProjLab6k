"""Login, sessions and server-side role checks.

Roles:
- planner: may read and change all data and calculate plans;
- viewer: may read data and calculate plans, but not change data.

Users are created from environment variables (.env) by `flask --app app seed-users`,
so no password is stored in the code or in the repository.
"""
import os

import click
from flask import Blueprint, jsonify, redirect, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_connection

ROLES = ("planner", "viewer")
MIN_PASSWORD_LENGTH = 8

# API paths that work without a login.
PUBLIC_API = {"/api/health", "/api/login"}
# Pages and files that work without a login (the login page itself).
PUBLIC_FILES = {"/login.html", "/login.js", "/style.css"}
# Requests that do not change data, so a viewer may send them.
READ_METHODS = {"GET", "HEAD", "OPTIONS"}
VIEWER_ALLOWED_WRITES = {"/api/optimize", "/api/logout"}

# Checked when the username does not exist, so the answer takes the same time.
_DUMMY_HASH = generate_password_hash("dummy-password-for-timing")

bp = Blueprint("auth", __name__)


def current_user():
    return session.get("user")


def check_access():
    """Runs before every request: login first, then the role."""
    path = request.path
    user = current_user()

    if path.startswith("/api/"):
        if path in PUBLIC_API:
            return None
        if user is None:
            return jsonify({"message": "Authentication required."}), 401
        if (
            request.method not in READ_METHODS
            and path not in VIEWER_ALLOWED_WRITES
            and user.get("role") != "planner"
        ):
            return jsonify({
                "message": "You do not have permission to change data."
            }), 403
        return None

    if path in PUBLIC_FILES:
        return None
    if user is None:
        return redirect("/login.html")
    return None


@bp.post("/api/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"message": "Invalid JSON data."}), 400

    username = data.get("username")
    password = data.get("password")
    if (
        not isinstance(username, str) or not username.strip()
        or not isinstance(password, str) or not password
    ):
        return jsonify({"message": "Username and password are required."}), 400

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password_hash, role "
                "FROM users WHERE username = %s",
                (username.strip(),)
            )
            row = cur.fetchone()

    if row is None:
        check_password_hash(_DUMMY_HASH, password)
        return jsonify({"message": "Invalid username or password."}), 401
    if not check_password_hash(row[2], password):
        return jsonify({"message": "Invalid username or password."}), 401

    session.clear()
    session.permanent = True
    session["user"] = {"id": row[0], "username": row[1], "role": row[3]}
    return jsonify({"username": row[1], "role": row[3]})


@bp.post("/api/logout")
def logout():
    session.clear()
    return "", 204


@bp.get("/api/me")
def me():
    user = current_user()
    return jsonify({"username": user["username"], "role": user["role"]})


@click.command("seed-users")
def seed_users_command():
    """Create or update the planner and viewer users from environment variables."""
    created = 0
    with get_connection() as conn:
        with conn.cursor() as cur:
            for role in ROLES:
                prefix = role.upper()
                username = os.getenv(f"{prefix}_USERNAME", "").strip()
                password = os.getenv(f"{prefix}_PASSWORD", "")
                if not username or not password:
                    click.echo(f"seed-users: {prefix}_USERNAME/{prefix}_PASSWORD not set, skipped.")
                    continue
                if len(username) < 3 or len(username) > 64:
                    raise click.ClickException(f"{prefix}_USERNAME must have 3-64 characters.")
                if len(password) < MIN_PASSWORD_LENGTH:
                    raise click.ClickException(
                        f"{prefix}_PASSWORD must have at least {MIN_PASSWORD_LENGTH} characters."
                    )
                cur.execute(
                    """
                    INSERT INTO users (username, password_hash, role)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (username)
                    DO UPDATE SET password_hash = EXCLUDED.password_hash,
                                  role = EXCLUDED.role
                    """,
                    (username, generate_password_hash(password), role)
                )
                created += 1
    click.echo(f"seed-users: {created} user(s) created or updated.")
