# ProjLab6k API Contract

This document defines the REST API contract used for communication between the frontend and backend of ProjLab6k.

## General rules

Base path:

```text
/api
```

Request and response bodies use JSON.

Frontend-facing field names use `camelCase`.

Example:

```json
{
  "profitPerUnit": 5.5,
  "availableTimePerDay": 8
}
```

Database column names may use `snake_case` internally.
Time values in this API are in hours. The database and optimizer use minutes.

Example:

```text
profit_per_unit
available_time_per_day
```

General CRUD API errors use the following format (optimization errors additionally include `status`):

```json
{
  "message": "Error description."
}
```

---

# Target endpoints

| Endpoint | Status in revised concept |
|---|---|
| `GET /api/health` | Unchanged |
| `POST /api/login`, `POST /api/logout`, `GET /api/me` | Implemented |
| `GET /api/orders`, `POST /api/orders`, `PUT /api/orders/{id}` | Implemented |
| `GET /api/machines`, `POST /api/machines`, `PUT /api/machines/{id}` | Implemented |
| `GET /api/processing-times`, `PUT /api/processing-times` | Implemented |
| `POST /api/optimize` | Implemented |

The previous `/api/books` endpoints are removed in the target design.

---

# Authentication and roles

Every endpoint except `GET /api/health` and `POST /api/login` requires a login.
The login creates a session cookie (signed, `HttpOnly`, `SameSite=Lax`, valid for 8 hours).
The pages (`/`, `/planner.html`, `/app.js`) redirect to `/login.html` without a login.

Roles are checked on the server:

| Role | Read data (`GET`) | Calculate a plan (`POST /api/optimize`) | Change data (`POST`/`PUT` orders, machines, processing times) |
|---|:---:|:---:|:---:|
| `planner` | yes | yes | yes |
| `viewer` | yes | yes | no — `403` |

Users are created from `.env` (`PLANNER_*`, `VIEWER_*`) by `flask --app app seed-users`, which the container runs at start-up.
The role is stored in the session at login, so a changed role applies after the next login.

Errors for every protected endpoint:

`401 Unauthorized` — no valid session:

```json
{
  "message": "Authentication required."
}
```

`403 Forbidden` — the role does not allow the change:

```json
{
  "message": "You do not have permission to change data."
}
```

## POST `/api/login`

### Request

```json
{
  "username": "planner",
  "password": "secret"
}
```

### Response — `200 OK`

Sets the session cookie.

```json
{
  "username": "planner",
  "role": "planner"
}
```

### Possible errors

| Status | Message |
|---|---|
| `400` | `Invalid JSON data.` / `Username and password are required.` |
| `401` | `Invalid username or password.` (the same for an unknown user and a wrong password) |

## POST `/api/logout`

Ends the session. Response: `204 No Content` without a body.

## GET `/api/me`

### Response — `200 OK`

```json
{
  "username": "planner",
  "role": "planner"
}
```

---

# Health

## GET `/api/health`

Checks whether the backend and database connection are available.

### Response — `200 OK`

```json
{
  "status": "ok"
}
```

### Possible errors

`503 Service Unavailable`

```json
{
  "message": "Database configuration error."
}
```

---

# Orders

Order object:

```json
{
  "id": 1,
  "name": "Order A",
  "profitPerUnit": 5.5
}
```

Fields:

| Field | Type | Description |
|---|---|---|
| `id` | integer | Order identifier |
| `name` | string | Order name |
| `profitPerUnit` | number | Profit earned per produced unit |

## GET `/api/orders`

Returns all orders.

### Response — `200 OK`

```json
[
  {
    "id": 1,
    "name": "Order A",
    "profitPerUnit": 5.5
  },
  {
    "id": 2,
    "name": "Order B",
    "profitPerUnit": 8.0
  }
]
```

If no orders exist:

```json
[]
```

---

## POST `/api/orders`

Creates a new order.

### Request

```json
{
  "name": "Order A",
  "profitPerUnit": 5.5
}
```

### Validation

- `name` must be a string;
- `name` must contain at least 2 characters;
- `profitPerUnit` must be a number;
- `profitPerUnit` cannot be negative.

### Response — `201 Created`

```json
{
  "id": 1,
  "name": "Order A",
  "profitPerUnit": 5.5
}
```

### Possible errors

`400 Bad Request`

```json
{
  "message": "Order name must have at least 2 characters."
}
```

```json
{
  "message": "Profit per unit must be a number."
}
```

```json
{
  "message": "Profit per unit cannot be negative."
}
```

---

## PUT `/api/orders/{id}`

Updates an existing order.

### Request

```json
{
  "name": "Updated Order",
  "profitPerUnit": 7.5
}
```

### Response — `200 OK`

```json
{
  "id": 1,
  "name": "Updated Order",
  "profitPerUnit": 7.5
}
```

### Possible errors

`400 Bad Request` — invalid input.

`404 Not Found`

```json
{
  "message": "Order not found."
}
```

---

# Machines

Machine object:

```json
{
  "id": 1,
  "name": "Printer 1",
  "availableTimePerDay": 8,
  "continuousPrintingTime": 4,
  "maintenanceTime": 1
}
```

Fields:

| Field | Type | Description |
|---|---|---|
| `id` | integer | Machine identifier |
| `name` | string | Machine name |
| `availableTimePerDay` | number | Daily available time including maintenance |
| `continuousPrintingTime` | number | Continuous printing limit before maintenance. A stored zero indicates an unconfigured limit. |
| `maintenanceTime` | number | Duration of one maintenance break |

## GET `/api/machines`

Returns all machines.

### Response — `200 OK`

```json
[
  {
    "id": 1,
    "name": "Printer 1",
    "availableTimePerDay": 8,
    "continuousPrintingTime": 4,
    "maintenanceTime": 1
  }
]
```

If no machines exist:

```json
[]
```

---

## POST `/api/machines`

Creates a new machine.

### Request

```json
{
  "name": "Printer 1",
  "availableTimePerDay": 8,
  "continuousPrintingTime": 4,
  "maintenanceTime": 1
}
```

### Validation

- `name` must be a string;
- `name` must contain at least 2 characters;
- `availableTimePerDay` must be a number;
- `availableTimePerDay` must be greater than `0` and at most `24` (hours per day).
- `continuousPrintingTime` and `maintenanceTime` are optional. A supplied continuous printing limit must be greater than zero. A supplied maintenance duration must be zero or greater.
- Omitting the settings when creating a machine stores zeros. The machine needs a positive continuous printing limit before optimization can use it.

### Response — `201 Created`

```json
{
  "id": 1,
  "name": "Printer 1",
  "availableTimePerDay": 8,
  "continuousPrintingTime": 4,
  "maintenanceTime": 1
}
```

### Possible errors

`400 Bad Request`

```json
{
  "message": "Machine name must have at least 2 characters."
}
```

```json
{
  "message": "Available time must be a number."
}
```

```json
{
  "message": "Available time must be greater than 0."
}
```

---

## PUT `/api/machines/{id}`

Updates an existing machine.

### Request

```json
{
  "name": "Updated Printer",
  "availableTimePerDay": 10,
  "continuousPrintingTime": 4,
  "maintenanceTime": 1
}
```

Omitted maintenance settings retain their stored values.

### Response — `200 OK`

```json
{
  "id": 1,
  "name": "Updated Printer",
  "availableTimePerDay": 10,
  "continuousPrintingTime": 4,
  "maintenanceTime": 1
}
```

### Possible errors

`400 Bad Request` — invalid input.

`404 Not Found`

```json
{
  "message": "Machine not found."
}
```

---

# Processing Times

A processing time defines how much machine time is required to produce one unit of a specific order on a specific machine.

Processing time object:

```json
{
  "orderId": 1,
  "machineId": 2,
  "time": 0.15
}
```

Fields:

| Field | Type | Description |
|---|---|---|
| `orderId` | integer | Order identifier |
| `machineId` | integer | Machine identifier |
| `time` | number | Processing time per unit |

The combination of `orderId` and `machineId` is unique.

## GET `/api/processing-times`

Returns all configured processing times.

### Response — `200 OK`

```json
[
  {
    "orderId": 1,
    "machineId": 1,
    "time": 0.15
  },
  {
    "orderId": 1,
    "machineId": 2,
    "time": 0.2
  }
]
```

If no processing times exist:

```json
[]
```

Results are ordered by `orderId`, then `machineId`.

---

## PUT `/api/processing-times`

Creates or updates the processing time for one order-machine pair.

The endpoint uses upsert behaviour:

- if the pair does not exist, it is created;
- if the pair already exists, its processing time is updated.

### Request

```json
{
  "orderId": 1,
  "machineId": 2,
  "time": 0.15
}
```

### Validation

- `orderId` must be an integer;
- `orderId` must reference an existing order;
- `machineId` must be an integer;
- `machineId` must reference an existing machine;
- `time` must be a finite JSON number (strings, booleans, `NaN` and `Infinity` are rejected);
- `time` cannot be negative.

PostgreSQL rounds the converted value to four decimal places in minutes. The response converts the stored value back to hours.

### Response — `200 OK`

```json
{
  "orderId": 1,
  "machineId": 2,
  "time": 0.15
}
```

### Possible errors

`400 Bad Request`

```json
{
  "message": "Processing time must be 0 or greater."
}
```

Other `400 Bad Request` messages:

- `"Invalid JSON data."`
- `"Order ID must be an integer."`
- `"Machine ID must be an integer."`
- `"Processing time must be a number."`
- `"Processing time is too large."`

`404 Not Found`

```json
{
  "message": "Order not found."
}
```

or

```json
{
  "message": "Machine not found."
}
```

---

# Optimization

The optimization endpoint calculates an optimal printing plan using the information already stored in the database.

The frontend sends the selected order IDs and planning dates, not the full order, machine or processing-time records.

Backend flow:

```text
POST /api/optimize
        ↓
Load data from PostgreSQL
        ↓
Validate period and selection; calculate total available time
        ↓
Convert data to optimizer input
        ↓
Run PuLP/CBC optimizer
        ↓
Convert optimizer output to API response
        ↓
Return result to frontend
```

## POST `/api/optimize`

### Request

```json
{
  "startDate": "2026-12-07",
  "endDate": "2026-12-13",
  "orderIds": [1, 2]
}
```

- Dates must be valid ISO calendar dates (`YYYY-MM-DD`); start must not be after end. Both dates are inclusive.
- `orderIds` is a nonempty array of unique existing integer order IDs.
- All calendar days count as working days in this draft. The backend multiplies each machine's daily available hours by the number of days, then converts to minutes. Maintenance cycles carry across days.
- Only selected orders participate. Their quantities may be zero. Every selected order must have explicit processing times for all machines and a positive time on at least one machine.

---

## Successful optimization

### Response — `200 OK`

```json
{
  "status": "optimal",
  "startDate": "2026-12-07",
  "endDate": "2026-12-13",
  "totalProfit": 1250,
  "items": [
    {"orderId": 1, "orderName": "Order A", "quantity": 250, "profit": 1250},
    {"orderId": 2, "orderName": "Order B", "quantity": 0, "profit": 0}
  ],
  "machines": [
    {"machineId": 1, "machineName": "Printer 1", "used": 56, "available": 56,
     "remaining": 0, "printingTime": 45, "maintenanceCount": 11, "maintenanceTime": 11,
     "effectivePrintingTime": 45, "utilizationPercent": 100}
  ]
}
```

Illustrative example: 7 days × 8 h/day; 4 h continuous printing limit and 1 h maintenance; Order A requires 0.18 h/unit and earns 5 EUR/unit, Order B requires the same time and earns less.

Fields:

### Root fields

| Field | Type | Description |
|---|---|---|
| `status` | string | Optimization status |
| `startDate`, `endDate` | string | Inclusive planning dates |
| `totalProfit` | number | Total profit of the calculated plan |
| `items` | array | Production plan |
| `machines` | array | Machine utilization information |

### Item fields

| Field | Type | Description |
|---|---|---|
| `orderId` | integer | Order identifier |
| `orderName` | string | Order name |
| `quantity` | integer | Quantity to produce |
| `profit` | number | Profit generated by this plan item |

### Machine fields

| Field | Type | Description |
|---|---|---|
| `machineId` | integer | Machine identifier |
| `machineName` | string | Machine name |
| `used` | number | Printing time plus maintenance time |
| `available` | number | Total available machine time |
| `remaining` | number | Remaining machine time |
| `printingTime` | number | Time spent printing |
| `maintenanceCount` | integer | Number of maintenance breaks |
| `maintenanceTime` | number | Total maintenance time |
| `effectivePrintingTime` | number | Maximum printing time given availability and breaks |
| `utilizationPercent` | number | Percentage of total available time used. Zero when availability is zero. |

---

## Infeasible optimization

With valid input, zero production is feasible. A solver result of `infeasible` is unexpected; treat it as a model/solver error (`503`, `solver_error`) rather than a normal business result.

---

## Invalid or missing input data

Examples:

- missing or invalid dates, reversed period, empty or unknown order IDs;
- no machines exist;
- required processing times are missing;
- a machine has an unconfigured continuous printing limit;
- database data is invalid.

Each selected order requires an explicit processing time for every machine. A stored zero means that the machine is unnecessary for that order; at least one processing time must be positive.

### Response — `400 Bad Request`

```json
{
  "status": "invalid_input",
  "message": "At least one order is required."
}
```

Solver responses use the same `status` and `message` fields.

| Status | HTTP response | Meaning |
|---|---|---|
| `unbounded` | 422 | Unexpected unbounded solver result; zero resource orders are rejected by input validation. |
| `solver_error` | 503 | CBC is unavailable, failed, or returned an invalid result. |
| `not_solved` | 503 | CBC could not prove an optimal plan. |

See the [optimization model](OptimizationModel.md) for the calculation and tests.

---

# Common HTTP status codes

| Status | Meaning |
|---|---|
| `200 OK` | Request completed successfully |
| `201 Created` | New resource created successfully |
| `204 No Content` | Logout completed |
| `400 Bad Request` | Invalid request or data |
| `401 Unauthorized` | Not logged in, or wrong username or password |
| `403 Forbidden` | Logged in, but the role does not allow the change |
| `404 Not Found` | Requested resource does not exist |
| `422 Unprocessable Content` | The optimization objective is unbounded |
| `503 Service Unavailable` | Database/backend configuration problem |

---

# Out of scope for the current contract

The following endpoints are not currently required by the existing frontend:

```text
DELETE /api/machines/{id}
DELETE /api/orders/{id}
```

They may be added later if corresponding functionality is introduced.

When a new API operation is introduced, this document must be updated before or together with its implementation.
