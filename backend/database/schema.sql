CREATE TABLE IF NOT EXISTS orders (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(255) NOT NULL
        CHECK (char_length(btrim(name)) >= 2),
    profit_per_unit NUMERIC(10,2) NOT NULL
        CHECK (profit_per_unit >= 0)
);

CREATE TABLE IF NOT EXISTS machines (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(255) NOT NULL
        CHECK (char_length(btrim(name)) >= 2),
    available_time_per_day NUMERIC(14,2) NOT NULL
        CHECK (
            available_time_per_day > 0
            AND available_time_per_day <= 1440
        ),
    continuous_printing_time NUMERIC(12,2) NOT NULL DEFAULT 0
        CHECK (continuous_printing_time >= 0),
    maintenance_time NUMERIC(12,2) NOT NULL DEFAULT 0
        CHECK (maintenance_time >= 0)
);

CREATE TABLE IF NOT EXISTS processing_times (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    machine_id INTEGER NOT NULL REFERENCES machines(id),
    processing_time NUMERIC(14,4) NOT NULL
        CHECK (processing_time >= 0),
    PRIMARY KEY (order_id, machine_id)
);

COMMENT ON COLUMN machines.available_time_per_day IS
    'Available machine time per day in minutes';

COMMENT ON COLUMN machines.continuous_printing_time IS
    'Printing time before maintenance in minutes';

COMMENT ON COLUMN machines.maintenance_time IS
    'Maintenance duration in minutes';

COMMENT ON COLUMN processing_times.processing_time IS
    'Processing time per order unit in minutes';