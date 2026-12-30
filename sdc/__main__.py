"""Command line: python -m sdc <command>"""
import argparse

import pandas as pd

from . import config
from .load import connect, export, load_folder


def show(db, title, query):
    print(f"\n{title}\n" + pd.read_sql(query, db).to_string(index=False))


def main():
    config.load_env()
    parser = argparse.ArgumentParser(prog="python -m sdc")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in [("prepare", "create the supplier Excel files from the real data"),
                       ("load", "check the files, fill the SQL database, export for Power BI"),
                       ("kpi", "show the supplier numbers"),
                       ("agent", "let the AI agent read the supplier messages and draft replies"),
                       ("evaluate", "measure the sorting of the messages against the labels"),
                       ("review", "approve or reject the drafts")]:
        command = sub.add_parser(name, help=text)
        if name in ("agent", "evaluate"):
            command.add_argument("--rules", action="store_true",
                                 help="use keyword rules instead of the AI model (no key needed)")
            command.add_argument("--limit", type=int, help="only the first N messages")
    args = parser.parse_args()

    if args.command == "prepare":
        from .prepare import prepare
        files, rows, planted = prepare()
        print(f"{files} Excel files with {rows} real order lines, {planted} planted changes")
        return
    db = connect()
    if args.command == "load":
        print(load_folder(db, config.INCOMING))
        export(db, config.POWERBI)
        print(f"Power BI tables written to {config.POWERBI}")
    elif args.command == "kpi":
        show(db, "Suppliers, most often late first",
             "SELECT * FROM v_supplier_kpi ORDER BY late_rank, supplier_id")
        show(db, "Last 12 months",
             "SELECT * FROM (SELECT * FROM v_monthly_kpi ORDER BY month DESC LIMIT 12) ORDER BY month")
        show(db, "Errors by reason", "SELECT reason, COUNT(*) AS n FROM errors GROUP BY 1 ORDER BY 2 DESC")
        show(db, "Open cases", "SELECT * FROM v_open_cases")
    else:
        from . import agent
        if args.command == "review":
            agent.review(db)
        else:
            agent.run(db, use_rules=args.rules, limit=args.limit, score=args.command == "evaluate")


if __name__ == "__main__":
    main()
