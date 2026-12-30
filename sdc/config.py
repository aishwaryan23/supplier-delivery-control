"""Paths and settings in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "scms_delivery_history.csv"
INCOMING = Path(os.environ.get("INCOMING_DIR", ROOT / "incoming"))
DEMO = ROOT / "flow-demo"
PLANTED = ROOT / "data" / "planted_changes.csv"
DB = Path(os.environ.get("DELIVERY_DB", ROOT / "delivery.db"))
POWERBI = ROOT / "powerbi-data"
MESSAGES = ROOT / "messages" / "supplier_messages.json"
OUTBOX = ROOT / "outbox"

COLUMNS = ["OrderLineID", "PONumber", "ItemName", "Country", "OrderedQty",
           "DeliveredQty", "UnitPrice", "PlannedDate", "DeliveredDate", "ShipmentMode"]


def load_env():
    """Read KEY=value lines from .env without overwriting real environment variables."""
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                if value.strip():
                    os.environ.setdefault(key.strip(), value.strip())
