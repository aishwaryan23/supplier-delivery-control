"""The business rules. The Power Automate flow uses exactly the same ones.

A row is rejected for the first rule it breaks:
  1. MISSING_VALUE   a required field is empty
  2. WRONG_QUANTITY  not a whole number, ordered <= 0, delivered < 0 or more than ordered
  3. DUPLICATE       this order line was already accepted
A good row opens a case when it is late or incomplete.
"""
from datetime import date, datetime

REQUIRED = ["OrderLineID", "PONumber", "OrderedQty", "DeliveredQty", "PlannedDate", "DeliveredDate"]
HIGH_PRIORITY_DAYS = 14


def is_empty(value):
    return value is None or value != value or str(value).strip() == ""


def as_int(value):
    """Return a whole number, or None when the value is not one."""
    try:
        number = float(str(value).strip())
        return int(number) if number == int(number) else None
    except (ValueError, OverflowError):
        return None


def as_date(value):
    if is_empty(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip()[:10])
    except ValueError:
        return None


def check_row(row, already_accepted):
    """Return the reason for rejecting the row, or None when the row is good."""
    if any(is_empty(row.get(c)) for c in REQUIRED):
        return "MISSING_VALUE"
    if as_date(row["PlannedDate"]) is None or as_date(row["DeliveredDate"]) is None:
        return "MISSING_VALUE"  # text such as "n/a" is not a usable date
    ordered, delivered = as_int(row["OrderedQty"]), as_int(row["DeliveredQty"])
    if ordered is None or delivered is None or ordered <= 0 or not 0 <= delivered <= ordered:
        return "WRONG_QUANTITY"
    if str(row["OrderLineID"]).strip() in already_accepted:
        return "DUPLICATE"
    return None


def days_late(planned, delivered):
    return max((as_date(delivered) - as_date(planned)).days, 0)


def case_for(late, ordered, delivered):
    """Return (case type, priority), or None when no case is needed."""
    short = delivered < ordered
    if not late and not short:
        return None
    kind = "Late and short" if late and short else "Late" if late else "Short"
    return kind, "High" if late > HIGH_PRIORITY_DAYS else "Normal"
