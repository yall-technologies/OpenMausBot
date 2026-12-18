"""One job: prove the shop watch, the panels, offline cache, and the small gates."""

import json
import sqlite3
from pathlib import Path

import pytest

from orchestrator.app_import import check
from orchestrator.heartbeat_watch import watch
from orchestrator.inbound_door import accept
from orchestrator.journal import record
from orchestrator.migration_lint import check as lint
from orchestrator.offline_cache import read, remember
from orchestrator.spec_row import ask, load
from orchestrator.spend import call
from orchestrator.trade_cases import compile_case
from orchestrator.video_plan import sign
from orchestrator.watch import abuse, appeal, sign_in_failed
from orchestrator.db.finish_event import finish_event
from orchestrator.db.journal_io import count_rows
from orchestrator.db.spend_io import by_tenant_app
from orchestrator.db.watch_io import alerts_for, report_state
from tests.plants import connect
from ui.panels import show, write


def test_abuse_is_acted_and_a_signin_burst_alerts(tmp_path: Path):
    conn = connect(tmp_path)
    assert abuse(conn, "r1", "barn", "spam") == "acted"
    appeal(conn, "r1", "it was a mistake")
    assert report_state(conn, "r1")[2] == "it was a mistake"
    for n in range(4):
        assert sign_in_failed(conn, "ada", f"2026-12-18 01:0{n}:00") is False
    assert sign_in_failed(conn, "ada", "2026-12-18 01:05:00") is True
    assert alerts_for(conn, "signin")[0][0] == "ada"


def test_panels_show_rows_and_refuse_a_write(tmp_path: Path):
    conn = connect(tmp_path)
    conn.execute("INSERT INTO customers (id, name) VALUES ('c1', 'Ada')")
    conn.execute("INSERT INTO money_rows (id, label, amount_cents) VALUES ('m1', 'cash', 500)")
    shown = show(conn)
    assert shown["customers"][0][1] == "Ada"
    assert shown["money"][0][2] == 500
    with pytest.raises(RuntimeError):
        write(conn, "customers", {"id": "c2"})


def test_offline_cache_spend_and_a_claimed_job(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("STUDIO_OFFLINE", "1")
    conn = connect(tmp_path)
    remember(conn, "pack", "the barn map")
    assert read(conn, "pack") == "the barn map"
    conn.execute("INSERT INTO events (id, kind, state, created_at) VALUES ('job1', 'status', 'claimed', '2026-12-18 01:00:00')")
    finish_event(conn, "job1", "done", None, 0, "2026-12-18 01:10:00")
    record(conn, {
        "id": "m1", "stream": "owner", "stream_seq": 1, "kind": "note",
        "payload": "hello", "occurred_at": "2026-12-18 01:11:00",
    })
    assert conn.execute("SELECT state FROM events WHERE id = 'job1'").fetchone()[0] == "done"
    other = sqlite3.connect(tmp_path / "tracker.db")
    assert other.execute("SELECT payload FROM journal WHERE id = 'm1'").fetchone()[0] == "hello"
    with pytest.raises(Exception):
        record(conn, {
            "id": "m1", "stream": "owner", "stream_seq": 2, "kind": "note",
            "payload": "changed", "occurred_at": "2026-12-18 01:12:00",
        })
    assert count_rows(conn) == 1
    assert call(conn, "call-1", "tenant-a", "barn", 900000)["allowed"] is True
    assert [tuple(row) for row in by_tenant_app(conn)] == [("tenant-a", "barn", 900000)]


def test_small_gates_and_the_current_spec_row(tmp_path: Path):
    with pytest.raises(RuntimeError):
        sign({}, 38)
    sign({"adverts": True}, 38)
    compiled = compile_case({"situation": "a shut gate", "right_answer": "open it", "why": "the herd is in"})
    assert compiled["expect"] == "open it"
    with pytest.raises(ValueError):
        lint("create table x (id int);")
    lint("set lock_timeout = '5s';\ncreate table x (id int);")
    with pytest.raises(ValueError):
        check("import { sql } from '../db'")
    check("import { withApp } from '../platform/with-app'")
    conn = connect(tmp_path)
    assert watch(conn, "2026-12-18 01:00:00", "2026-12-18 01:11:00", False) == "stale"
    assert watch(conn, "2026-12-18 01:20:00", "2026-12-18 01:21:00", True) == "returned"
    prd = Path("docs/STUDIO_PRD.md")
    load(conn, prd, "B47.4")
    first = ask(conn, "B47.4")
    load(conn, prd, "B47.4")
    second = ask(conn, "B47.4")
    assert second["source_line"] == first["source_line"]
    assert conn.execute("SELECT COUNT(*) FROM spec_rows WHERE piece = 'B47.4' AND valid_to IS NULL").fetchone()[0] == 1
    sources = json.loads(Path("control/inbound_sources.json").read_text())
    assert sources == ["payment", "uptime", "error", "support", "report"]
    import hashlib
    import hmac
    secret = "src"
    for source in sources:
        payload = '{"id":"' + source + '"}'
        signature = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
        row = {"id": source, "source": source, "kind": "note", "received_at": "2026-12-18 01:00:00", "payload": payload}
        assert accept(conn, row, signature, secret) == 200
        assert accept(conn, row, signature, secret) == 200
        assert conn.execute("SELECT COUNT(*) FROM inbound_bodies WHERE id = ?", (source,)).fetchone()[0] == 1
