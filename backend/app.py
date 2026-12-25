import math
import os
import secrets
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import psycopg
from flask import Flask, jsonify, request, send_from_directory

from auth import bp as auth_bp, check_access, seed_users_command
from db import DatabaseConfigurationError, get_connection
from optimizer import optimize
from optimization_service import load_optimizer_input, format_optimization_result

# In Docker the frontend is copied next to app.py; in the repository it is ../frontend.
BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = (
    BASE_DIR / "frontend"
    if (BASE_DIR / "frontend").is_dir()
    else BASE_DIR.parent / "frontend"
)

app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path=""
)

# The session secret comes from .env. Without it a random key is used:
# the app still works, but everyone is logged out after each restart.
app.secret_key = os.getenv("SECRET_KEY", "").strip() or secrets.token_hex(32)
if not os.getenv("SECRET_KEY", "").strip():
    app.logger.warning("SECRET_KEY is not set; using a temporary random key.")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "0") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
)

app.register_blueprint(auth_bp)
app.before_request(check_access)
app.cli.add_command(seed_users_command)


@app.get("/")
def home():
    return send_from_directory(app.static_folder, "planner.html")


@app.get("/api/health")
def health():
    with get_connection() as conn:
        conn.execute("SELECT 1")

    return jsonify({"status": "ok"})

def validate_order(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid JSON data.")

    name = data.get("name")
    profit = data.get("profitPerUnit")

    if not isinstance(name, str) or len(name.strip()) < 2:
        raise ValueError(
            "Order name must have at least 2 characters."
        )

    name = name.strip()

    if len(name) > 255:
        raise ValueError("Order name is too long.")

    if isinstance(profit, bool) or not isinstance(profit, (int, float)):
        raise ValueError("Profit per unit must be a number.")

    profit = Decimal(str(profit))

    if not profit.is_finite():
        raise ValueError("Profit per unit must be a finite number.")

    if profit < 0:
        raise ValueError("Profit per unit cannot be negative.")

    if profit > Decimal("99999999.99"):
        raise ValueError("Profit per unit is too large.")

    profit = profit.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return name, profit

@app.get("/api/orders")
def get_orders():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, profit_per_unit
                FROM orders
                ORDER BY id
            """)
            rows = cur.fetchall()

    return jsonify([
        {
            "id": row[0],
            "name": row[1],
            "profitPerUnit": float(row[2])
        }
        for row in rows
    ])

@app.post("/api/orders")
def add_order():
    data = request.get_json(silent=True)

    try:
        name, profit = validate_order(data)
    except ValueError as error:
        return jsonify({"message": str(error)}), 400

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO orders (name, profit_per_unit)
                VALUES (%s, %s)
                RETURNING id, name, profit_per_unit
            """, (name, profit))

            row = cur.fetchone()

    return jsonify({
        "id": row[0],
        "name": row[1],
        "profitPerUnit": float(row[2])
    }), 201

@app.put("/api/orders/<int:order_id>")
def update_order(order_id):
    data = request.get_json(silent=True)

    try:
        name, profit = validate_order(data)
    except ValueError as error:
        return jsonify({"message": str(error)}), 400

    if not 1 <= order_id <= 2147483647:
        return jsonify({"message": "Order not found."}), 404

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE orders
                SET name = %s,
                    profit_per_unit = %s
                WHERE id = %s
                RETURNING id, name, profit_per_unit
            """, (name, profit, order_id))

            row = cur.fetchone()

    if row is None:
        return jsonify({"message": "Order not found."}), 404

    return jsonify({
        "id": row[0],
        "name": row[1],
        "profitPerUnit": float(row[2])
    }), 200

MINUTES_PER_HOUR = 60


def hours_to_minutes(hours: float) -> Decimal:
    """Convert API hours to the database unit."""
    return Decimal(str(hours)) * MINUTES_PER_HOUR


def minutes_to_hours(minutes: Decimal | float) -> float:
    """Convert database or optimizer minutes to API hours."""
    return float(minutes / MINUTES_PER_HOUR)


def machine_times(data: dict) -> tuple[Decimal, Decimal | None, Decimal | None]:
    """Read daily availability and maintenance settings in API hours."""
    times = []

    for field, label, optional, zero_allowed, limit in (
        ("availableTimePerDay", "Available time per day", False, False, 10**12),
        ("continuousPrintingTime", "Continuous printing time", True, False, 10**10),
        ("maintenanceTime", "Maintenance time", True, True, 10**10),
    ):
        if optional and field not in data:
            times.append(None)
            continue

        raw = data.get(field)

        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError(f"{label} must be a finite number.")

        try:
            value = float(raw)
        except (ValueError, OverflowError):
            raise ValueError(f"{label} must be a finite number.") from None

        if not math.isfinite(value):
            raise ValueError(f"{label} must be a finite number.")

        if value < 0 or (value == 0 and not zero_allowed):
            minimum = "0 or greater" if zero_allowed else "greater than 0"
            raise ValueError(f"{label} must be {minimum}.")

        if field == "availableTimePerDay" and value > 24:
            raise ValueError(
                "Available time per day cannot exceed 24 hours."
            )

        minutes = hours_to_minutes(value)

        if minutes >= limit - Decimal("0.005"):
            raise ValueError(f"{label} is too large to store.")

        minutes = minutes.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        if minutes == 0 and not zero_allowed:
            raise ValueError(f"{label} is too small to store.")

        times.append(minutes)

    return tuple(times)


def machine_response(
    machine_id: int,
    name: str,
    available: Decimal,
    continuous: Decimal,
    maintenance: Decimal
) -> dict:
    """Serialize stored machine times in API hours."""
    return {
        "id": machine_id,
        "name": name,
        "availableTimePerDay": minutes_to_hours(available),
        "continuousPrintingTime": minutes_to_hours(continuous),
        "maintenanceTime": minutes_to_hours(maintenance),
    }

@app.get("/api/machines")
def get_machines():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, available_time_per_day,
                       continuous_printing_time, maintenance_time
                FROM machines
                ORDER BY id
            """)
            rows = cur.fetchall()

    return jsonify([machine_response(*row) for row in rows])


@app.post("/api/machines")
def add_machine():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"message": "Invalid JSON data."}), 400

    name = data.get("name")
    if not isinstance(name, str) or len(name.strip()) < 2:
        return jsonify({
            "message": "Machine name must have at least 2 characters."
        }), 400

    if len(name.strip()) > 255:
        return jsonify({
            "message": "Machine name is too long."
        }), 400

    try:
        available, continuous, maintenance = machine_times(data)
    except ValueError as error:
        return jsonify({"message": str(error)}), 400

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO machines
                    (name, available_time_per_day, continuous_printing_time, maintenance_time)
                VALUES (%s, %s, COALESCE(%s, 0), COALESCE(%s, 0))
                RETURNING id, name, available_time_per_day, continuous_printing_time, maintenance_time
                """,
                (name.strip(), available, continuous, maintenance)
            )
            row = cur.fetchone()

    return jsonify(machine_response(*row)), 201


@app.put("/api/machines/<int:machine_id>")
def update_machine(machine_id):
    if not 1 <= machine_id <= 2147483647:
        return jsonify({
            "message": "Machine not found."
        }), 404    
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"message": "Invalid JSON data."}), 400

    name = data.get("name")
    if not isinstance(name, str) or len(name.strip()) < 2:
        return jsonify({
            "message": "Machine name must have at least 2 characters."
        }), 400

    if len(name.strip()) > 255:
        return jsonify({
            "message": "Machine name is too long."
        }), 400
    
    try:
        available, continuous, maintenance = machine_times(data)
    except ValueError as error:
        return jsonify({"message": str(error)}), 400

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE machines
                SET name = %s,
                    available_time_per_day = %s,
                    continuous_printing_time = COALESCE(%s, continuous_printing_time),
                    maintenance_time = COALESCE(%s, maintenance_time)
                WHERE id = %s
                RETURNING id, name, available_time_per_day, continuous_printing_time, maintenance_time
                """,
                (name.strip(), available, continuous, maintenance, machine_id)
            )
            updated = cur.fetchone()

    if updated is None:
        return jsonify({"message": "Machine not found."}), 404

    return jsonify(machine_response(*updated))


def is_integer_id(value):
    # bool is a subclass of int in Python, so True/False must be rejected explicitly.
    return isinstance(value, int) and not isinstance(value, bool)


@app.get("/api/processing-times")
def get_processing_times():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT order_id, machine_id, processing_time
                FROM processing_times
                ORDER BY order_id, machine_id
            """)
            rows = cur.fetchall()

    processing_times = [
        {
            "orderId": row[0],
            "machineId": row[1],
            "time": minutes_to_hours(row[2])
        }
        for row in rows
    ]

    return jsonify(processing_times)


@app.put("/api/processing-times")
def upsert_processing_time():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid JSON data."}), 400

    order_id = data.get("orderId")
    machine_id = data.get("machineId")
    time = data.get("time")

    if not is_integer_id(order_id):
        return jsonify({"message": "Order ID must be an integer."}), 400

    if not is_integer_id(machine_id):
        return jsonify({"message": "Machine ID must be an integer."}), 400

    if not 1 <= order_id <= 2147483647:
        return jsonify({"message": "Order not found."}), 404

    if not 1 <= machine_id <= 2147483647:
        return jsonify({"message": "Machine not found."}), 404

    if not isinstance(time, (int, float)) or isinstance(time, bool):
        return jsonify({"message": "Processing time must be a number."}), 400

    try:
        time = float(time)
    except OverflowError:
        return jsonify({"message": "Processing time is too large."}), 400

    # Python's JSON parser accepts NaN/Infinity; PostgreSQL NUMERIC would store NaN.
    if not math.isfinite(time):
        return jsonify({"message": "Processing time must be a number."}), 400

    if time < 0:
        return jsonify({
            "message": "Processing time must be 0 or greater."
        }), 400

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM orders WHERE id = %s", (order_id,))
            if cur.fetchone() is None:
                return jsonify({"message": "Order not found."}), 404

            cur.execute("SELECT 1 FROM machines WHERE id = %s", (machine_id,))
            if cur.fetchone() is None:
                return jsonify({"message": "Machine not found."}), 404

            try:
                cur.execute(
                    """
                    INSERT INTO processing_times
                        (order_id, machine_id, processing_time)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (order_id, machine_id)
                    DO UPDATE SET processing_time = EXCLUDED.processing_time
                    RETURNING processing_time
                    """,
                    (order_id, machine_id, hours_to_minutes(time))
                )
            except psycopg.errors.NumericValueOutOfRange:
                conn.rollback()
                return jsonify({
                    "message": "Processing time is too large."
                }), 400

            # Return the value as stored (the column rounds to 4 decimals).
            stored_time = cur.fetchone()[0]

    return jsonify({
        "orderId": order_id,
        "machineId": machine_id,
        "time": minutes_to_hours(stored_time)
    })

def validate_optimization_request(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid JSON data.")

    start_date = data.get("startDate")
    end_date = data.get("endDate")
    order_ids = data.get("orderIds")

    try:
        if not isinstance(start_date, str):
            raise ValueError

        if not isinstance(end_date, str):
            raise ValueError

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)

        if start.isoformat() != start_date:
            raise ValueError

        if end.isoformat() != end_date:
            raise ValueError

    except ValueError:
        raise ValueError(
            "Dates must be valid and use YYYY-MM-DD format."
        ) from None

    if start > end:
        raise ValueError(
            "Start date cannot be after end date."
        )

    if not isinstance(order_ids, list) or not order_ids:
        raise ValueError("At least one order is required.")

    if any(
        not is_integer_id(order_id)
        or not 1 <= order_id <= 2147483647
        for order_id in order_ids
    ):
        raise ValueError("Invalid order ID.")

    if len(order_ids) != len(set(order_ids)):
        raise ValueError("Order IDs must be unique.")

    days = (end - start).days + 1

    return start_date, end_date, order_ids, days

@app.post("/api/optimize")
def optimize_plan():
    """Calculate an optimal plan for selected orders and dates."""
    data = request.get_json(silent=True)

    try:
        start_date, end_date, order_ids, days = \
            validate_optimization_request(data)

        with get_connection() as conn:
            conn.execute(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ READ ONLY"
            )

            optimizer_data = load_optimizer_input(
                conn, order_ids, days
            )

    except ValueError as error:
        return jsonify({
            "status": "invalid_input",
            "message": str(error)
        }), 400

    plan = optimize(
        optimizer_data["orders"],
        optimizer_data["machines"],
        optimizer_data["processing_times"]
    )

    response, status_code = format_optimization_result(
        plan, optimizer_data
    )

    if response["status"] == "optimal":
        response["startDate"] = start_date
        response["endDate"] = end_date

    return jsonify(response), status_code


@app.errorhandler(DatabaseConfigurationError)
def handle_database_configuration_error(error):
    return jsonify({"message": str(error)}), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)