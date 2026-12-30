"""Turn the real USAID data into Excel files, as if each supplier had sent them.

Real: order lines, quantities ordered, prices, planned and delivered dates.
Made up: the short deliveries and the data errors planted here. Every planted
change is written to data/planted_changes.csv. Supplier names are replaced by
codes, so no real company is shown with made-up errors.
"""
import random
import shutil

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.worksheet.table import Table, TableStyleInfo

from . import config

SEED = 42
SHORT_SHARE = 0.03
ERROR_SHARE = 0.04
ERROR_KINDS = ["MISSING_PO", "MISSING_DATE", "TEXT_QUANTITY", "TOO_MANY", "DUPLICATE"]
EXPECTED_REASON = {"MISSING_PO": "MISSING_VALUE", "MISSING_DATE": "MISSING_VALUE",
                   "TEXT_QUANTITY": "WRONG_QUANTITY", "TOO_MANY": "WRONG_QUANTITY",
                   "DUPLICATE": "DUPLICATE"}


def read_real():
    d = pd.read_csv(config.RAW, encoding="utf-8-sig")
    out = pd.DataFrame({
        "OrderLineID": d["ID"].astype(str), "PONumber": d["PO / SO #"],
        "ItemName": d["Molecule/Test Type"], "Country": d["Country"],
        "OrderedQty": d["Line Item Quantity"], "DeliveredQty": d["Line Item Quantity"],
        "UnitPrice": d["Pack Price"],
        "PlannedDate": pd.to_datetime(d["Scheduled Delivery Date"], format="%d-%b-%y"),
        "DeliveredDate": pd.to_datetime(d["Delivered to Client Date"], format="%d-%b-%y"),
        "ShipmentMode": d["Shipment Mode"].fillna("Not recorded"), "Vendor": d["Vendor"],
    })
    # "Direct Drop" = sent by the supplier itself, not from the programme's own warehouse
    out = out[(d["Fulfill Via"] == "Direct Drop") & (out["PlannedDate"].dt.year >= 2013)]
    counts = out["Vendor"].value_counts()
    keep = sorted(counts[counts >= 20].index)
    codes = {name: f"SUP-{i:02d}" for i, name in enumerate(keep, 1)}
    out = out[out["Vendor"].isin(keep)].copy()
    out["Supplier"] = out["Vendor"].map(codes)
    return out.drop(columns="Vendor").sort_values(["PlannedDate", "OrderLineID"])


def write_excel(rows, path):
    """Write one sheet with an Excel table called Deliveries (Power Automate needs a table)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Deliveries"
    ws.append(config.COLUMNS)
    for row in rows:
        ws.append([None if pd.isna(row[c]) else
                   (row[c].to_pydatetime() if isinstance(row[c], pd.Timestamp) else row[c])
                   for c in config.COLUMNS])
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for r in range(2, ws.max_row + 1):
        ws.cell(r, 8).number_format = ws.cell(r, 9).number_format = "yyyy-mm-dd"
    for letter, width in zip("ABCDEFGHIJ", [13, 15, 42, 18, 12, 13, 11, 13, 14, 14]):
        ws.column_dimensions[letter].width = width
    table = Table(displayName="Deliveries", ref=f"A1:J{ws.max_row}")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(table)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def plant_error(row, kind):
    row = dict(row)
    if kind == "MISSING_PO":
        row["PONumber"] = None
    elif kind == "MISSING_DATE":
        row["DeliveredDate"] = None
    elif kind == "TEXT_QUANTITY":
        row["DeliveredQty"] = "see note"
    elif kind == "TOO_MANY":
        row["DeliveredQty"] = int(row["OrderedQty"]) * 10
    return row


def shorten(row, rng):
    row = dict(row)
    ordered = int(row["OrderedQty"])
    row["DeliveredQty"] = min(ordered - 1, int(ordered * rng.uniform(0.6, 0.97)))
    return row


def prepare():
    rng = random.Random(SEED)
    data = read_real()
    if (config.ROOT / "incoming").exists():
        shutil.rmtree(config.ROOT / "incoming")
    planted, files = [], 0
    data["Quarter"] = data["PlannedDate"].dt.to_period("Q").astype(str)
    for (quarter, supplier), group in data.groupby(["Quarter", "Supplier"]):
        name, rows = f"{quarter}_{supplier}.xlsx", []
        for row in group.to_dict("records"):
            chance = rng.random()
            if chance < ERROR_SHARE:
                kind = rng.choice(ERROR_KINDS)
                rows.append(plant_error(row, kind))
                if kind == "DUPLICATE":
                    rows.append(dict(row))
                planted.append([name, row["OrderLineID"], kind, EXPECTED_REASON[kind]])
            elif chance < ERROR_SHARE + SHORT_SHARE and row["OrderedQty"] > 1:
                rows.append(shorten(row, rng))
                planted.append([name, row["OrderLineID"], "SHORT_DELIVERY", ""])
            else:
                rows.append(row)
        write_excel(rows, config.ROOT / "incoming" / name)
        files += 1
    pd.DataFrame(planted, columns=["file", "OrderLineID", "planted", "expected_reason"]
                 ).to_csv(config.PLANTED, index=False)
    make_demo(data)
    return files, len(data), len(planted)


def make_demo(data):
    """Three small files for testing the Power Automate flow by hand."""
    rng = random.Random(7)
    late = (data["DeliveredDate"] - data["PlannedDate"]).dt.days
    big = data["OrderedQty"] >= 100
    ok = data[(late <= 0) & big].head(14).to_dict("records")
    slow = data[(late > 0) & big].head(2).to_dict("records")
    write_excel(ok[:6], config.DEMO / "1_all_good.xlsx")
    write_excel([ok[6], plant_error(ok[7], "MISSING_PO"), plant_error(ok[8], "TEXT_QUANTITY"),
                 plant_error(ok[9], "TOO_MANY"), ok[0], plant_error(ok[10], "MISSING_DATE")],
                config.DEMO / "2_with_errors.xlsx")
    write_excel([ok[11], slow[0], shorten(ok[12], rng), shorten(slow[1], rng)],
                config.DEMO / "3_late_and_short.xlsx")
