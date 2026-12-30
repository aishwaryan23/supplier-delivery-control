PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS files (
    file_name   TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    total_rows  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS deliveries (
    order_line_id  TEXT PRIMARY KEY,          -- the database itself blocks duplicates too
    file_name      TEXT NOT NULL REFERENCES files(file_name),
    supplier_id    TEXT NOT NULL,
    po_number      TEXT NOT NULL,
    item_name      TEXT,
    country        TEXT,
    ordered_qty    INTEGER NOT NULL CHECK (ordered_qty > 0),
    delivered_qty  INTEGER NOT NULL CHECK (delivered_qty BETWEEN 0 AND ordered_qty),
    unit_price     REAL,
    planned_date   TEXT NOT NULL,
    delivered_date TEXT NOT NULL,
    shipment_mode  TEXT,
    days_late      INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS errors (
    error_id      INTEGER PRIMARY KEY,
    file_name     TEXT NOT NULL REFERENCES files(file_name),
    supplier_id   TEXT NOT NULL,
    excel_row     INTEGER NOT NULL,
    order_line_id TEXT,
    planned_date  TEXT,
    reason        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cases (
    case_id       INTEGER PRIMARY KEY,
    order_line_id TEXT NOT NULL UNIQUE REFERENCES deliveries(order_line_id),
    case_type     TEXT NOT NULL,
    priority      TEXT NOT NULL,
    status        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS drafts (
    message_id  TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    po_number   TEXT NOT NULL,
    category    TEXT NOT NULL,
    summary     TEXT NOT NULL,
    attention   INTEGER NOT NULL,
    reply       TEXT NOT NULL,
    made_by     TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'WAITING'   -- WAITING, APPROVED or REJECTED
);
