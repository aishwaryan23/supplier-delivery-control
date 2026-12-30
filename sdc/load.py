"""Read the Excel files, check every row and store the result in SQL."""
import re
import sqlite3

import pandas as pd

from . import checks, config

# Assumption for the history: cases from before this date are treated as closed.
OPEN_CASES_FROM = "2015-04-01"


def connect(path=None):
    db = sqlite3.connect(path or config.DB)
    db.row_factory = sqlite3.Row
    for name in ("schema.sql", "views.sql"):
        db.executescript((config.ROOT / "sql" / name).read_text(encoding="utf-8"))
    return db


def load_file(db, path):
    """Load one file. Returns (good, bad, cases), or None if it was loaded before."""
    if db.execute("SELECT 1 FROM files WHERE file_name = ?", [path.name]).fetchone():
        return None
    match = re.search(r"SUP-\d+", path.name)
    supplier = match.group() if match else "DEMO"
    table = pd.read_excel(path, dtype=object)
    missing = [c for c in config.COLUMNS if c not in table.columns]
    if missing:
        raise ValueError(f"{path.name}: missing columns {missing}")
    accepted = {r[0] for r in db.execute("SELECT order_line_id FROM deliveries")}
    good = bad = cases = 0
    with db:  # one transaction: a file is loaded completely or not at all
        db.execute("INSERT INTO files VALUES (?,?,?)", [path.name, supplier, len(table)])
        for excel_row, row in enumerate(table.to_dict("records"), start=2):
            line = None if checks.is_empty(row["OrderLineID"]) else str(row["OrderLineID"]).strip()
            reason = checks.check_row(row, accepted)
            if reason:
                day = checks.as_date(row["PlannedDate"])
                db.execute("INSERT INTO errors (file_name, supplier_id, excel_row, order_line_id,"
                           " planned_date, reason) VALUES (?,?,?,?,?,?)",
                           [path.name, supplier, excel_row, line, day and day.isoformat(), reason])
                bad += 1
                continue
            ordered, delivered = checks.as_int(row["OrderedQty"]), checks.as_int(row["DeliveredQty"])
            planned, arrived = checks.as_date(row["PlannedDate"]), checks.as_date(row["DeliveredDate"])
            late = checks.days_late(planned, arrived)
            db.execute("INSERT INTO deliveries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       [line, path.name, supplier, str(row["PONumber"]).strip(), row["ItemName"],
                        row["Country"], ordered, delivered, row["UnitPrice"], planned.isoformat(),
                        arrived.isoformat(), row["ShipmentMode"], late])
            accepted.add(line)
            good += 1
            case = checks.case_for(late, ordered, delivered)
            if case:
                status = "Open" if planned.isoformat() >= OPEN_CASES_FROM else "Closed"
                db.execute("INSERT INTO cases (order_line_id, case_type, priority, status)"
                           " VALUES (?,?,?,?)", [line, *case, status])
                cases += 1
    return good, bad, cases


def load_folder(db, folder):
    totals = {"files": 0, "skipped": 0, "good": 0, "bad": 0, "cases": 0}
    for path in sorted(folder.glob("*.xlsx")):
        if path.name.startswith("~$"):  # lock file of an open workbook
            continue
        result = load_file(db, path)
        if result is None:
            totals["skipped"] += 1
            continue
        totals["files"] += 1
        for key, value in zip(("good", "bad", "cases"), result):
            totals[key] += value
    return totals


def export(db, folder):
    """Write the tables that Power BI reads."""
    folder.mkdir(exist_ok=True)
    queries = {
        "deliveries": "SELECT order_line_id, supplier_id, po_number, item_name, country, ordered_qty,"
                      " delivered_qty, unit_price, planned_date, delivered_date, shipment_mode,"
                      " days_late FROM deliveries ORDER BY planned_date, order_line_id",
        "errors": "SELECT error_id, supplier_id, file_name, excel_row, order_line_id,"
                  " planned_date, reason FROM errors",
        "cases": "SELECT c.case_id, d.supplier_id, c.order_line_id, d.planned_date, c.case_type,"
                 " c.priority, c.status FROM cases c JOIN deliveries d USING (order_line_id)",
        "suppliers": "SELECT DISTINCT supplier_id FROM files ORDER BY 1",
    }
    for name, query in queries.items():
        pd.read_sql(query, db).to_csv(folder / f"{name}.csv", index=False)
