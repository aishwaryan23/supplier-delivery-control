import json
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

import pandas as pd
import pytest

from sdc import agent, checks, config
from sdc.load import connect, load_file, load_folder

GOOD = {"OrderLineID": "1", "PONumber": "PO-1", "OrderedQty": 10, "DeliveredQty": 10,
        "PlannedDate": date(2015, 1, 1), "DeliveredDate": date(2015, 1, 1)}


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    database = connect(tmp_path_factory.mktemp("db") / "test.db")
    load_folder(database, config.ROOT / "incoming")
    return database


@pytest.mark.parametrize("change, reason", [
    ({}, None),
    ({"PONumber": "  "}, "MISSING_VALUE"),
    ({"DeliveredDate": None}, "MISSING_VALUE"),
    ({"DeliveredDate": "n/a"}, "MISSING_VALUE"),
    ({"DeliveredQty": "see note"}, "WRONG_QUANTITY"),
    ({"DeliveredQty": 2.5}, "WRONG_QUANTITY"),
    ({"DeliveredQty": 11}, "WRONG_QUANTITY"),
    ({"DeliveredQty": -1}, "WRONG_QUANTITY"),
    ({"OrderedQty": 0, "DeliveredQty": 0}, "WRONG_QUANTITY"),
    ({"DeliveredQty": 0}, None),
])
def test_rules(change, reason):
    assert checks.check_row({**GOOD, **change}, set()) == reason


def test_duplicate_rule():
    assert checks.check_row(GOOD, {"1"}) == "DUPLICATE"


@pytest.mark.parametrize("late, ordered, delivered, expected", [
    (0, 10, 10, None), (3, 10, 10, ("Late", "Normal")), (15, 10, 10, ("Late", "High")),
    (0, 10, 9, ("Short", "Normal")), (20, 10, 9, ("Late and short", "High"))])
def test_cases(late, ordered, delivered, expected):
    assert checks.case_for(late, ordered, delivered) == expected


def test_early_delivery_is_not_late():
    assert checks.days_late(date(2015, 1, 10), date(2015, 1, 5)) == 0


def test_all_planted_errors_are_found_and_nothing_else(db):
    planted = pd.read_csv(config.PLANTED, dtype=str, keep_default_na=False)
    planted = planted[planted["expected_reason"] != ""]
    expected = sorted(zip(planted["file"], planted["OrderLineID"], planted["expected_reason"]))
    found = sorted(tuple(r) for r in db.execute("SELECT file_name, order_line_id, reason FROM errors"))
    assert found == expected


def test_no_row_is_lost(db):
    total = db.execute("SELECT SUM(total_rows) FROM files").fetchone()[0]
    good = db.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0]
    bad = db.execute("SELECT COUNT(*) FROM errors").fetchone()[0]
    assert total == good + bad


def test_second_load_changes_nothing(db):
    before = db.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0]
    result = load_folder(db, config.ROOT / "incoming")
    assert result["files"] == 0
    assert db.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0] == before


def test_sql_views_match_pandas(db):
    d = pd.read_sql("SELECT * FROM deliveries", db)
    for row in db.execute("SELECT * FROM v_supplier_kpi"):
        mine = d[d["supplier_id"] == row["supplier_id"]]
        assert row["on_time_pct"] == pytest.approx((mine["days_late"] == 0).mean() * 100, abs=0.051)


def test_demo_files_give_the_results_in_the_guide(tmp_path):
    database = connect(tmp_path / "demo.db")
    results = [load_file(database, p) for p in sorted(config.DEMO.glob("*.xlsx"))]
    assert results == [(6, 0, 0), (1, 5, 0), (4, 0, 3)]


def test_broken_file_is_not_half_loaded(tmp_path):
    database = connect(tmp_path / "x.db")
    path = tmp_path / "bad.xlsx"
    pd.DataFrame({"Wrong": [1]}).to_excel(path, index=False)
    with pytest.raises(ValueError):
        load_file(database, path)
    assert database.execute("SELECT COUNT(*) FROM files").fetchone()[0] == 0


# --- AI agent, tested with a scripted model instead of a real one ---

MESSAGE = {"id": "M01", "supplier_id": "SUP-09", "po_number": "SCMS-239730",
           "text": "The flight was cancelled.", "label": "TRANSPORT"}
RESULT = {"category": "TRANSPORT", "summary": "Flight cancelled.", "needs_attention": False,
          "reply": "Thank you for the information about order SCMS-239730."}


def call(name, **arguments):
    return {"tool_calls": [{"id": "c", "type": "function",
                            "function": {"name": name, "arguments": json.dumps(arguments)}}]}


def scripted(*answers):
    answers = list(answers)
    seen = []

    def model(chat):
        seen.append(json.loads(json.dumps(chat)))
        return answers.pop(0) if answers else {"content": "?"}
    model.seen = seen
    return model


def test_agent_uses_the_tool_and_returns_the_result(db):
    model = scripted(call("get_delivery", po_number="SCMS-239730"), call("submit_result", **RESULT))
    assert agent.ask_agent(db, MESSAGE, model) == RESULT
    assert '"days_late": 7' in model.seen[1][-1]["content"]


def test_agent_cannot_read_another_suppliers_order(db):
    assert "error" in agent.get_delivery(db, "SUP-01", "SCMS-239730")


def test_invented_number_is_rejected_then_corrected(db):
    wrong = {**RESULT, "reply": "Order SCMS-239730: we accept 20 percent more."}
    model = scripted(call("submit_result", **wrong), call("submit_result", **RESULT))
    assert agent.ask_agent(db, MESSAGE, model) == RESULT
    assert "numbers without a source" in model.seen[1][-1]["content"]


@pytest.mark.parametrize("change", [{"category": "OTHER"}, {"reply": "Hello"}, {"summary": ""},
                                    {"reply": "SCMS-239730 http://x.example"},
                                    {"needs_attention": "no"}])
def test_bad_results_are_rejected(change):
    assert agent.find_problems({**RESULT, **change}, MESSAGE, [])


def test_agent_gives_up_after_the_step_limit(db):
    assert agent.ask_agent(db, MESSAGE, scripted()) is None


def test_drafts_wait_for_a_person_and_decisions_stay(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUTBOX", tmp_path / "outbox")
    database = connect(tmp_path / "d.db")
    agent.run(database, use_rules=True, limit=3)
    assert not config.OUTBOX.exists()
    answers = iter(["a", "r", "q"])
    agent.review(database, ask=lambda _: next(answers))
    agent.run(database, use_rules=True, limit=3)
    states = sorted(r[0] for r in database.execute("SELECT status FROM drafts"))
    assert states == ["APPROVED", "REJECTED", "WAITING"]
    assert len(list(config.OUTBOX.iterdir())) == 1


def test_real_http_call_with_a_local_server(db, monkeypatch):
    """Runs the true network code, including the wait after 'too many requests'."""
    requests_seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests_seen.append(body)
            limited = len(requests_seen) == 1
            data = b"{}" if limited else json.dumps(
                {"choices": [{"message": call("submit_result", **RESULT)}]}).encode()
            self.send_response(429 if limited else 200)
            self.send_header("retry-after", "0")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("LLM_URL", f"http://127.0.0.1:{server.server_port}/")
    assert agent.ask_agent(db, MESSAGE) == RESULT
    server.shutdown()
    assert len(requests_seen) == 2 and requests_seen[1]["tools"]
