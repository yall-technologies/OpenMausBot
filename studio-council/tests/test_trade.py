"""One job: a missing trade pack asks once, and a contradicted fact fails the gate."""

from pathlib import Path

from orchestrator.db.trade_io import insert_fact
from orchestrator.trade_gate import gate, setup_card
from tests.plants import connect


def test_a_trade_without_a_pack_asks_once(tmp_path: Path):
    conn = connect(tmp_path)
    first = setup_card(conn, "equine", "2026-12-18 01:00:00")
    second = setup_card(conn, "equine", "2026-12-18 02:00:00")
    assert first == "setup card: practitioner sitting for equine"
    assert second is None


def test_a_planted_wrong_fact_names_the_row(tmp_path: Path):
    conn = connect(tmp_path)
    insert_fact(conn, {
        "id": 7, "trade": "equine", "claim": "the gate ships on Friday",
        "source": "owner", "date_read": "2026-12-18",
    })
    assert setup_card(conn, "equine", "2026-12-18 01:00:00") is None
    assert gate(conn, "equine", "the gate ships on Monday") == "7"
    assert gate(conn, "equine", "the gate ships on Friday") is None
