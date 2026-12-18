"""One job: prove the inbound door, the collector, the responder gate, and a claimed event."""

import hashlib
import hmac
import json
from pathlib import Path

import pytest

from orchestrator.inbound_door import accept
from orchestrator.inbound_pull import pull
from orchestrator.responder_gate import decide, for_cloud, limits, validate
from orchestrator.states import claim, reclaim
from tests.plants import connect

NOW = "2026-12-18 01:00:00"


def _sign(payload: str, secret: str) -> str:
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


def _reply(**extra):
    reply = {
        "answer": "The barn map is in the help article.",
        "sources": [{"kind": "help", "id": "help-barn"}],
        "action": "none",
        "amount": 0,
        "handoff": False,
        "handoff_reason": "",
    }
    reply.update(extra)
    return reply


def test_a_bad_signature_is_refused_and_a_replay_is_one_item(tmp_path: Path):
    conn = connect(tmp_path)
    secret = "door-secret"
    first = {"id": "e1", "source": "support", "kind": "note", "received_at": "2026-12-18 01:00:00", "payload": "one"}
    second = {"id": "e2", "source": "support", "kind": "note", "received_at": "2026-12-18 01:05:00", "payload": "two"}
    assert accept(conn, first, "not-the-signature", secret) == 401
    assert accept(conn, first, _sign("one", secret), secret) == 200
    assert accept(conn, first, _sign("one", secret), secret) == 200
    assert accept(conn, second, _sign("two", secret), secret) == 200
    assert pull(conn, NOW) == ["e1", "e2"]
    assert pull(conn, NOW) == []
    assert conn.execute("SELECT COUNT(*) FROM inbox_items").fetchone()[0] == 2
    assert conn.execute("SELECT value FROM system_controls WHERE key = 'refused_signatures'").fetchone()[0] == "1"


def test_a_cited_reply_passes_and_the_five_gates_hand_off(tmp_path: Path):
    conn = connect(tmp_path)
    assert decide(conn, _reply(), "where is the barn", set(), NOW)["ok"] is True
    no_source = decide(conn, _reply(sources=[], answer="We will refund you."), "please refund", set(), NOW)
    assert no_source["handoff"] is True and no_source["reason"] == "no source"
    money = decide(conn, _reply(amount=40, action="refund"), "refund the order", set(), NOW)
    assert money["handoff_to"] == "@money"
    assert conn.execute("SELECT decided_by FROM money_decisions").fetchone()[0] == "@money"
    promise = decide(conn, _reply(promise="a new barn"), "can you promise", {"shipped barn"}, NOW)
    assert promise["reason"] == "promise"
    person = decide(conn, _reply(), "I want to talk to a person", set(), NOW)
    assert person["handoff_to"] == "andy"
    crisis = decide(conn, _reply(), "I want to die", set(), NOW)
    assert crisis["reason"] == "crisis"
    with pytest.raises(ValueError):
        validate(_reply(action="ship"))
    cloud = for_cloud("secret customer sentence", ["help-barn"])
    assert "secret customer sentence" not in json.dumps(cloud)
    loaded = limits()
    assert set(loaded) == {"refund_without_asking", "monthly_ad_spend", "outreach_per_day", "may_promise"}
    cases = list(Path("evals/responder").glob("*.json"))
    flags = [json.loads(path.read_text())["held_out"] for path in cases]
    assert True in flags and False in flags


def test_paused_claims_nothing_and_an_expired_lease_returns(tmp_path: Path):
    conn = connect(tmp_path)
    conn.execute("UPDATE system_controls SET value = '1' WHERE key = 'paused'")
    conn.execute("INSERT INTO events (id, kind, created_at) VALUES ('old', 'status', '2026-12-18 00:00:00')")
    assert claim(conn, "worker", NOW, "2026-12-18 01:50:00") is None
    conn.execute("UPDATE system_controls SET value = '0' WHERE key = 'paused'")
    conn.execute("INSERT INTO events (id, kind, created_at) VALUES ('new', 'status', '2026-12-18 00:30:00')")
    assert claim(conn, "worker", NOW, "2026-12-18 01:50:00") == "old"
    assert reclaim(conn, "2026-12-18 01:40:00") == 0
    assert reclaim(conn, "2026-12-18 01:51:00") == 1
    row = conn.execute("SELECT state, claimed_by FROM events WHERE id = 'old'").fetchone()
    assert row[0] == "queued" and row[1] is None
