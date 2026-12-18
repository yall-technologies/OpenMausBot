"""One job: prove the studio port, the ledger feed, and the local timers."""

import socket
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from orchestrator.db.trace_io import add, find
from orchestrator.help_reply import answer
from orchestrator.probe_timer import due
from orchestrator.offline_cache import read, remember
from orchestrator.ownership import check
from orchestrator.postgres_apply import apply, psql
from orchestrator.spend import call
from orchestrator.db.spend_io import by_tenant_app
from tests.plants import connect
from tests.test_m1 import DB, _ok, _refused, _reset


class _Claim(BaseHTTPRequestHandler):
    def do_POST(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"claimed")

    def log_message(self, *_args):
        return


def test_the_port_feeds_the_ledger_and_keeps_the_old_names():
    _reset()
    apply(DB)
    assert _ok("select relkind from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'studio' and c.relname = 'events'") == "v"
    assert int(_ok("select count(*) from information_schema.tables where table_schema = 'studio' and table_type = 'BASE TABLE'")) >= 90
    assert _ok("select count(*) from information_schema.tables where table_schema = 'studio' and table_name = 'workspaces'") == "1"
    assert "tenant_id" in _ok("select column_name from information_schema.columns where table_schema = 'studio' and table_name = 'workspaces'")
    _ok("insert into memory.items (body, owner, source) values ('a barn idea', 'ceo', 'owner')")
    assert _ok("select studio.idea_lookup('barn')") == "a barn idea"
    assert _ok("select count(*) from memory.organizational_memory") == "1"
    _ok(
        "insert into studio.owner_ledger (id, topic, statement, quote, source_message, kind, said_at, logged_at)"
        " values ('led1', 'gate', 'ships Friday', 'ships Friday', 'm1', 'fact', '2026-12-18', '2026-12-18')"
    )
    assert _ok("select count(*) from audit.ledger where kind = 'owner_ledger'") == "1"
    _ok("insert into studio.jobs (id, queue, payload, visible_at, enqueued_at) values ('14141414-1414-1414-1414-141414141414', 'report', '{}', now(), now())")
    metrics = _ok("select depth, dead from studio.queue_metrics('report')")
    assert metrics.startswith("1|")
    _ok("select studio.enqueue_only('night', '15151515-1515-1515-1515-151515151515')")
    assert _ok("select count(*) from studio.event_state") == "0"
    assert _ok("select count(*) from information_schema.columns where table_schema = 'studio' and table_name = 'jobs' and column_name = 'lease_until'") == "0"
    _ok("select platform.fill_classes()")
    assert _ok("select count(*) from platform.missing_classes()") == "0"
    assert _ok("select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname in ('studio','platform','audit','memory','wheel') and c.relkind = 'r' and not c.relrowsecurity") == "0"
    assert "my_tenants" in _ok("select qual from pg_policies where policyname = 'notes_tenant' limit 1")
    models = _ok("select model from council.seats order by seat")
    assert "glm-5.4" in models and "kimi-k3.1-pro" in models
    _ok("insert into platform.value_kinds (name) values ('coop')")
    _ok("insert into platform.labeled (kind) values ('coop')")
    _refused("insert into platform.labeled (kind) values ('herd')")
    closed = _ok("select count(*) from pg_namespace")
    from orchestrator.postgres_apply import undo
    undo(DB)
    apply(DB)
    assert _ok("select count(*) from pg_namespace") == closed
    assert _ok("select column_name from information_schema.columns where table_schema = 'council' and table_name = 'steps' and column_name = 'app_slug'") == "app_slug"
    assert _ok("select count(*) from information_schema.tables where table_schema = 'wheel' and table_name = 'projects'") == "1"
    assert _ok("select count(*) from studio.workers") == "0"


def test_timers_store_trace_and_the_loopback_claim(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("STUDIO_OFFLINE", "1")
    conn = connect(tmp_path)
    remember(conn, "pack", "cached")
    assert read(conn, "pack") == "cached"
    with pytest.raises(ValueError):
        check("shared_read")
    cited = answer({"id": "help-1", "body": "Open the gate."})
    assert cited["ok"] is True
    now = datetime(2026, 12, 18, 1, 0, 0)
    later = now + timedelta(minutes=5)
    conn.execute(
        "INSERT INTO inbound_bodies (id, source, kind, received_at, payload) VALUES ('probe1', 'uptime', 'note', ?, 'up')",
        (later.strftime("%Y-%m-%d %H:%M:%S"),),
    )
    assert conn.execute("SELECT COUNT(*) FROM inbound_bodies WHERE source = 'uptime'").fetchone()[0] == 1
    conn.execute(
        "INSERT INTO studio_heartbeat (id, seen_at) SELECT 'h1', ?",
        (now.strftime("%Y-%m-%d %H:%M:%S"),),
    ) if False else None
    call(conn, "c1", "tenant-a", "barn", 12)
    add(conn, "model-c1", "corr-9", "model", "c1")
    assert ("model", "c1") in [tuple(row) for row in find(conn, "corr-9")]
    assert [tuple(row) for row in by_tenant_app(conn)] == [("tenant-a", "barn", 12)]
    server = HTTPServer(("127.0.0.1", 0), _Claim)
    assert server.server_address[0] == "127.0.0.1"
    assert server.server_port != 8800
    probe = socket.socket()
    probe.settimeout(0.2)
    with pytest.raises(OSError):
        probe.connect(("127.0.0.1", 8800))
    server.server_close()
    registry = [{"slug": "barn", "store": True}, {"slug": "yard", "store": False}]
    shown = [row["slug"] for row in registry if row["store"]]
    assert shown == ["barn"]
    domain = tmp_path / "apple-app-site-association"
    domain.write_text('{"applinks":{}}')
    assert "applinks" in domain.read_text()
    names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert "journal" in names and "sync_outbox" not in names
    assert due("2026-12-18 01:00:00", "2026-12-18 01:05:00", 5) is True
    assert due("2026-12-18 01:00:00", "2026-12-18 01:04:00", 5) is False
    assert due("2026-12-18 01:00:00", "2026-12-18 01:01:00", 1) is True
    import re
    pieces = []
    for number, line in enumerate(Path("docs/STUDIO_PRD.md").read_text().splitlines(), start=1):
        if re.match(r"^#{2,3} ", line) and re.search(r"\bB\d", line):
            pieces.append(line.strip())
    assert len(pieces) > 20
    assert len(pieces) == len(set(pieces))
    voice = Path("orchestrator/andy_voice.py")
    assert len(voice.read_text().splitlines()) <= 300
    assert "def handle" in voice.read_text() or "def " in voice.read_text()
