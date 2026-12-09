"""Database adapter and HTTP response mapping for the printing optimizer.

All machine and processing times are in MINUTES inside this module.
The Flask API returns machine times in HOURS to match existing frontend.
"""


def load_optimizer_input(connection, order_ids, days):
    """Prepare optimizer input for the selected planning period."""

    with connection.cursor() as cur:
        cur.execute("""
            SELECT id, profit_per_unit, name
            FROM orders
            WHERE id = ANY(%s)
            ORDER BY id
        """, (order_ids,))

        order_rows = cur.fetchall()

        cur.execute("""
            SELECT id, available_time_per_day,
                   continuous_printing_time,
                   maintenance_time, name
            FROM machines
            ORDER BY id
        """)

        machine_rows = cur.fetchall()

        cur.execute("""
            SELECT order_id, machine_id, processing_time
            FROM processing_times
            WHERE order_id = ANY(%s)
            ORDER BY order_id, machine_id
        """, (order_ids,))

        processing_rows = cur.fetchall()

    existing_order_ids = {
        row[0] for row in order_rows
    }

    if existing_order_ids != set(order_ids):
        raise ValueError(
            "One or more selected orders do not exist."
        )

    if not machine_rows:
        raise ValueError(
            "At least one machine is required."
        )

    for machine_id, available, continuous, maintenance, name in machine_rows:
        if not all(
            value.is_finite()
            for value in (available, continuous, maintenance)
        ):
            raise ValueError(
                f"Machine '{name}' has invalid time settings."
            )

        if not 0 < available <= 1440 or maintenance < 0:
            raise ValueError(
                f"Machine '{name}' has invalid time settings."
            )

        if continuous <= 0:
            raise ValueError(
                f"Machine '{name}' requires a positive "
                "continuous printing limit."
            )

    processing_matrix = {
        (order_id, machine_id): time
        for order_id, machine_id, time in processing_rows
    }

    for order_id, profit, order_name in order_rows:
        if not profit.is_finite() or profit < 0:
            raise ValueError(
                f"Order '{order_name}' has invalid profit."
            )

        has_positive_time = False

        for machine_id, _, _, _, machine_name in machine_rows:
            key = (order_id, machine_id)

            if key not in processing_matrix:
                raise ValueError(
                    f"Missing processing time for order "
                    f"'{order_name}' on machine '{machine_name}'."
                )

            time = processing_matrix[key]

            if not time.is_finite() or time < 0:
                raise ValueError(
                    f"Invalid processing time for order "
                    f"'{order_name}' on machine '{machine_name}'."
                )

            if time > 0:
                has_positive_time = True

        if not has_positive_time:
            raise ValueError(
                f"Order '{order_name}' must have positive "
                "processing time on at least one machine."
            )

    return {
        "orders": [
            {
                "id": order_id,
                "profit_per_unit": profit
            }
            for order_id, profit, _ in order_rows
        ],

        "machines": [
            {
                "id": machine_id,
                "available_time": available * days,
                "continuous_printing_time": continuous,
                "maintenance_time": maintenance
            }
            for machine_id, available, continuous,
                maintenance, _ in machine_rows
        ],

        "processing_times": [
            {
                "order_id": order_id,
                "machine_id": machine_id,
                "time": time
            }
            for order_id, machine_id, time in processing_rows
        ],

        "order_names": {
            row[0]: row[2] for row in order_rows
        },

        "machine_names": {
            row[0]: row[4] for row in machine_rows
        }
    }

def _minutes_to_hours(minutes):
    """Convert optimizer minute values into frontend hour values."""
    return float(minutes / 60)


def format_optimization_result(plan, optimizer_data):
    """Return (JSON-compatible response body, HTTP status code).

    The optimizer's own output contract is unchanged. This mapping matches
    the frontend's camelCase JSON fields in API_CONTRACT.md.
    """
    if plan["status"] == "infeasible":
        return {
            "status": "solver_error",
            "message": plan["message"]
        }, 503

    if plan["status"] != "optimal":
        status_code = {
            "invalid_input": 400,
            "unbounded": 422,
            "solver_error": 503,
            "not_solved": 503,
        }[plan["status"]]

        return plan, status_code

    order_names = optimizer_data["order_names"]
    machine_names = optimizer_data["machine_names"]

    return {
        "status": plan["status"],
        "totalProfit": plan["total_profit"],
        "items": [
            {
                "orderId": item["order_id"],
                "orderName": order_names[item["order_id"]],
                "quantity": item["quantity"],
                "profit": item["profit"],
            }
            for item in plan["items"]
        ],
        "machines": [
            {
                "machineId": machine["machine_id"],
                "machineName": machine_names[machine["machine_id"]],
                "used": _minutes_to_hours(machine["used_time"]),
                "available": _minutes_to_hours(machine["available_time"]),
                "remaining": _minutes_to_hours(machine["remaining_time"]),
                "printingTime": _minutes_to_hours(machine["printing_time"]),
                "maintenanceCount": machine["maintenance_count"],
                "maintenanceTime": _minutes_to_hours(machine["maintenance_time"]),
                "effectivePrintingTime": _minutes_to_hours(machine["effective_printing_time"]),
                "utilizationPercent": machine["utilization_percent"],
            }
            for machine in plan["machines"]
        ],
    }, 200
