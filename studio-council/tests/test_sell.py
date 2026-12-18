"""One job: prove stage readiness, the books, the offer sheet, price, and a mocked registrar."""

from pathlib import Path

import pytest

from orchestrator.books import guarantee_ok, scoreboard
from orchestrator.db.domain_io import row
from orchestrator.domains import buy, check_name
from orchestrator.intake_card import answer, send
from orchestrator.metrics_gate import allow
from orchestrator.offer_sheet import channel_counts, check_proof, check_sheet
from orchestrator.sell import agent_close, outreach, plan, promises_map
from orchestrator.stage_ready import first_gap
from tests.plants import connect


class Registrar:
    def __init__(self, taken: bool, price: int, moved: int | None = None):
        self.taken = taken
        self._price = price
        self.moved = moved if moved is not None else price
        self.bought = []

    def check(self, name: str):
        return self.taken, self._price

    def near(self, name: str):
        return [name + "-1", name + "-2", name + "-3"]

    def price(self, name: str) -> int:
        return self.moved

    def order(self, name, price, years, auto_renew, registrant) -> str:
        self.bought.append(registrant)
        return "order-1"

    def renewal(self, order_id: str) -> str:
        return "2027-12-18"

    def confirmed(self, order_id: str) -> bool:
        return True


def test_a_specialist_without_a_procedure_names_that_layer(tmp_path: Path):
    conn = connect(tmp_path)
    conn.execute("INSERT INTO stage_roles (specialist, role) VALUES ('closer', 'seller')")
    assert first_gap(conn, "closer", None) == "procedure"
    conn.execute(
        "INSERT INTO procedures (kind, version, steps_json, updated_at) VALUES ('closer', 1, '[]', '2026-12-18')"
    )
    metric = {"definition": "closes", "data_source": "transactions", "update_rhythm": "daily", "owner": "@money", "range": "green"}
    assert first_gap(conn, "closer", metric) == "loop"


def test_cash_and_promised_revenue_trace_to_different_transactions(tmp_path: Path):
    conn = connect(tmp_path)
    conn.execute("INSERT INTO transactions (id, kind, amount_cents) VALUES ('t1', 'cash', 500), ('t2', 'promised', 900)")
    board = scoreboard(conn)
    assert board["cash_received"] == 500 and board["cash_transactions"] == ["t1"]
    assert board["promised_revenue"] == 900 and board["promised_transactions"] == ["t2"]
    conn.execute(
        "INSERT INTO kpi_values (node_id, as_of, value, colour) VALUES ('refunds', '2026-12-18', '1', 'green')"
    )
    assert guarantee_ok(conn, "refunds") is True
    assert guarantee_ok(conn, "made-up") is False


def test_offer_outreach_and_a_report_number(tmp_path: Path):
    with pytest.raises(ValueError):
        check_sheet({"benefits": "faster chores"})
    check_sheet({"benefits": "faster", "audience": "barns", "not_for": "cities", "pass_mark": "10", "date": "2026-12-18"})
    with pytest.raises(ValueError):
        check_proof("12", None)
    check_proof("12", "customer:4")
    report = channel_counts([{"channel": "mail", "reached": 3, "replied": 2, "booked": 1}])
    assert set(report[0]) == {"channel", "reached", "replied", "booked"}
    unknown = plan("UNKNOWN")
    assert unknown["outreach"] is False and unknown["demo"] is False
    assert plan(12000)["stages"] == ["stages", "lost-deal tags", "three questions"]
    with pytest.raises(RuntimeError):
        agent_close(9)
    agent_close(10)
    with pytest.raises(ValueError):
        promises_map(["a new barn"], {"a new barn": "idea"})
    promises_map(["a new barn"], {"a new barn": "planned"})
    with pytest.raises(RuntimeError):
        outreach("growth", True)
    outreach("@growth", True)
    with pytest.raises(ValueError):
        allow({"definition": "closes"})


def test_a_taken_name_and_a_moved_price(tmp_path: Path):
    conn = connect(tmp_path)
    taken = check_name(Registrar(True, 1190), "barn", "barn")
    assert taken["near"] == ["barn-1", "barn-2", "barn-3"]
    assert taken["subdomain"] == "barn.horsegpt.com"
    free = check_name(Registrar(False, 1190), "barn", "barn")
    assert free["near"] == [] and free["subdomain"] is None
    with pytest.raises(RuntimeError):
        buy(conn, Registrar(True, 1190, moved=1300), name="barn", expected_price=1190, years=1,
            auto_renew=True, registrant="ada", customer="ada", deploy_card_id="card-1", approved={"card-1"})
    with pytest.raises(RuntimeError):
        buy(conn, Registrar(True, 1190), name="barn", expected_price=1190, years=1,
            auto_renew=True, registrant="ada", customer="ada", deploy_card_id="card-9", approved={"card-1"})
    order = buy(conn, Registrar(True, 1190), name="barn", expected_price=1190, years=1,
                auto_renew=True, registrant="ada", customer="ada", deploy_card_id="card-1", approved={"card-1"})
    watched = row(conn, order)
    assert watched[0] == "order-1" and watched[1] == "2027-12-18" and watched[2] == 1


def test_the_intake_card_sends_one_message_and_starts(tmp_path: Path):
    conn = connect(tmp_path)
    questions = [
        {"text": "who it is for", "ask_whom": "owner", "default": "barn owners"},
        {"text": "what it must do on day one", "ask_whom": "owner", "default": "list chores"},
        {"text": "what it must never do", "ask_whom": "owner", "default": "invent prices"},
        {"text": "paid or free", "ask_whom": "owner", "default": "paid"},
        {"text": "one real example", "ask_whom": "owner", "default": "Ada checks the gate"},
    ]
    sent = send(conn, questions, {}, "2026-12-18 12:00:00")
    assert sent["messages"] == 1 and sent["started"] is True
    assert sent["body"].count("\n") == 4
    with pytest.raises(ValueError):
        send(conn, [{"text": "which database", "ask_whom": "owner", "default": "sqlite"}], {}, "2026-12-18 12:01:00")
    with pytest.raises(ValueError):
        send(conn, [{"text": "who it is for", "ask_whom": "owner", "default": "barns"}], {"who it is for": "barns"}, "2026-12-18 12:02:00")
    profile = tmp_path / "profile.md"
    assert answer(conn, "one real example", "Ada checks the gate", "2026-12-18 12:00:00", "2026-12-18 12:10:00", profile) == "replan"
    assert conn.execute("SELECT COUNT(*) FROM events WHERE kind = 'plan'").fetchone()[0] == 1
    assert conn.execute("SELECT example FROM owner_examples").fetchone()[0] == "Ada checks the gate"
    assert answer(conn, "paid or free", "free", "2026-12-18 12:00:00", "2026-12-18 12:40:00", profile) == "inbox"
    assert "paid or free: free" in profile.read_text()
