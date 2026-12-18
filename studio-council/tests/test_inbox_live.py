"""Live HTTP coverage for the studio inbox, schedules, and loops."""

import json
import plistlib
import sqlite3
import subprocess
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from orchestrator.db.unit import open_readonly
from orchestrator.intake_splitter import split_message
from orchestrator.server import make_server
from orchestrator.studio import ROOT, Studio

NOW = "2026-12-17T15:00:00"


def horse_repo(path: Path) -> Path:
    origin = path / "origin.git"
    horse = path / "horse"
    subprocess.check_call(["git", "init", "--bare", str(origin)], stdout=subprocess.DEVNULL)
    subprocess.check_call(["git", "clone", str(origin), str(horse)], stdout=subprocess.DEVNULL)
    (horse / "README").write_text("horse\n")
    subprocess.check_call(["git", "-C", str(horse), "add", "README"])
    subprocess.check_call(["git", "-C", str(horse), "config", "user.email", "studio@example.com"])
    subprocess.check_call(["git", "-C", str(horse), "config", "user.name", "Studio"])
    subprocess.check_call(["git", "-C", str(horse), "commit", "-m", "init"], stdout=subprocess.DEVNULL)
    subprocess.check_call(["git", "-C", str(horse), "branch", "-M", "main"])
    subprocess.check_call(["git", "-C", str(horse), "push", "-u", "origin", "main"], stdout=subprocess.DEVNULL)
    return horse


def boot(tmp: Path, loops: Path | None = None):
    horse = horse_repo(tmp / "git")
    worktrees = tmp / "worktrees"
    context = tmp / "context"
    db = tmp / "tracker.db"
    studio = Studio.open(
        db, horse, worktrees, loops or ROOT / "control" / "loops.json",
        ROOT / "memory" / "owner" / "profile.md", context, ROOT / "control" / "owner_terms.json",
    )
    httpd = make_server(studio, "127.0.0.1", 0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    return studio, httpd, base


def call(base: str, method: str, path: str, body: dict | None = None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(base + path, data=data, method=method)
    if body is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request) as response:
            raw = response.read()
            content = response.headers.get("Content-Type", "")
            payload = json.loads(raw) if "json" in content else raw
            return response.status, payload
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        return exc.code, payload


def register(base: str, slug: str, summary: str):
    status, payload = call(base, "POST", "/api/workspaces", {
        "slug": slug, "title": summary, "summary": summary, "now": NOW, "with_worktree": True,
    })
    assert status == 201, payload
    return payload


@pytest.fixture()
def live(tmp_path):
    studio, httpd, base = boot(tmp_path)
    yield studio, base
    httpd.shutdown()


def test_health_is_loopback_and_readonly(live, tmp_path):
    studio, base = live
    status, health = call(base, "GET", "/health")
    assert status == 200 and health["ok"] is True
    assert studio.unit.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    with pytest.raises(ValueError):
        make_server(studio, "0.0.0.0", 0)
    sock = __import__("socket").socket()
    try:
        with pytest.raises(OSError):
            sock.connect(("127.0.0.2", int(base.rsplit(":", 1)[1])))
    finally:
        sock.close()
    readonly = open_readonly(studio.db_path)
    with pytest.raises(sqlite3.OperationalError):
        readonly.execute("INSERT INTO system_controls (key, value) VALUES ('nope', '1')")
    readonly.close()


def test_five_topics_merge_ask_and_new_idea(live):
    _, base = live
    topics = {
        "haybarn": "alpha hay barn supplies",
        "vetshots": "bravo vet records shots",
        "feedstore": "charlie feed store pricing",
        "tackshop": "delta tack shop bridles",
        "lessonbook": "echo lesson book recap",
    }
    for slug, summary in topics.items():
        register(base, slug, summary)
    body = "\n".join(f"[task] {summary}" if slug != "vetshots" else f"[bug] {summary}" for slug, summary in topics.items())
    status, filed = call(base, "POST", "/api/messages", {
        "message_id": "m-five", "thread_id": "growth", "author": "owner", "source": "thread", "body": body, "now": NOW,
    })
    assert status == 200, filed
    assert filed["receipt"].startswith("Got it, 5 pieces.")
    assert "yesterday" not in filed["receipt"].lower()
    assert filed["model_called_for_reply"] is False
    code, items = call(base, "GET", "/api/inbox")
    by_text = {row["text"]: row for row in items}
    assert set(by_text) == set(topics.values())
    assert {by_text[text]["workspace"] for text in topics.values()} == set(topics)
    status, again = call(base, "POST", "/api/messages", {
        "message_id": "m-five", "thread_id": "other", "author": "owner", "source": "thread", "body": body, "now": NOW,
    })
    assert again["reason"] == "replay"
    assert len(call(base, "GET", "/api/inbox")[1]) == 5
    status, merged = call(base, "POST", "/api/messages", {
        "message_id": "m-again", "thread_id": "other", "author": "owner", "source": "thread",
        "body": "alpha hay barn supplies", "now": NOW,
    })
    assert merged["routed"][0]["action"] == "merge"
    sources = json.loads(next(row["source_message_ids"] for row in call(base, "GET", "/api/inbox")[1] if row["text"] == "alpha hay barn supplies"))
    assert sources == ["m-five", "m-again"]
    register(base, "fencea", "fence boards shared")
    register(base, "fenceb", "fence boards shared")
    status, asked = call(base, "POST", "/api/messages", {
        "message_id": "m-ask", "thread_id": "growth", "author": "owner", "source": "thread",
        "body": "fence boards shared", "now": NOW, "timeout_seconds": 0,
    })
    asks = [row for row in asked["routed"] if row["action"] == "ask"]
    assert len(asks) == 1
    assert "Reply 1, 2 or 3" in asks[0]["question"]
    later = (datetime.fromisoformat(NOW) + timedelta(seconds=1)).isoformat(timespec="seconds")
    call(base, "POST", "/api/tick", {"now": later})
    filed_to = [row for row in call(base, "GET", "/api/inbox")[1] if row["text"] == "fence boards shared"]
    assert len(filed_to) == 1 and filed_to[0]["workspace"] == "fencea"
    status, created = call(base, "POST", "/api/messages", {
        "message_id": "m-new", "thread_id": "growth", "author": "owner", "source": "thread",
        "body": "[new_idea] quantum sled workshop", "now": NOW,
    })
    made = created["routed"][0]
    assert made["action"] == "create"
    assert made["questions"] <= 5
    prompts = " ".join(row["prompt"] for row in made["card"]["questions"])
    assert "paid or free" not in prompts.lower()
    assert "who is it for" not in prompts.lower()
    code, page = call(base, "GET", "/")
    assert b"File it" in page and b"<main" in page
    code, script = call(base, "GET", "/inbox.js")
    assert b"/api/messages" in script
    assert call(base, "GET", "/etc/passwd")[0] == 404


def test_refusals_panic_status_and_checkoff(live):
    studio, base = live
    register(base, "haybarn", "alpha hay barn supplies")
    code, bot = call(base, "POST", "/api/messages", {
        "message_id": "bot-1", "thread_id": "growth", "author": "bot:growth", "source": "thread", "body": "hello", "now": NOW,
    })
    assert bot["captured"] is False and bot["reason"] == "bot"
    code, proxy = call(base, "POST", "/api/messages", {
        "message_id": "proxy-1", "thread_id": "growth", "author": "owner", "source": "proxy", "body": "hello", "now": NOW,
    })
    assert proxy["reason"] == "proxy"
    assert call(base, "POST", "/api/messages", {
        "message_id": "empty", "thread_id": "growth", "author": "owner", "source": "thread", "body": "   ", "now": NOW,
    })[0] == 400
    code, tech = call(base, "POST", "/api/messages", {
        "message_id": "tech", "thread_id": "growth", "author": "owner", "source": "thread",
        "body": "[question] Should we add a database index now", "now": NOW,
    })
    assert tech["routed"][0]["action"] == "refused"
    owner_asks = [row for row in call(base, "GET", "/api/out?to=owner")[1] if row["kind"] == "ask"]
    assert owner_asks == []
    code, panic = call(base, "POST", "/api/messages", {
        "message_id": "panic", "thread_id": "growth", "author": "owner", "source": "thread",
        "body": "local audit haybarn", "now": NOW,
    })
    assert panic["panic"] == "haybarn" and panic["model_called"] is False
    assert call(base, "GET", "/api/status")[1][0]["state"]
    row = studio.control.workspace("haybarn")
    assert row["paused"] == 1
    code, mapped = call(base, "POST", "/api/messages", {
        "message_id": "term", "thread_id": "growth", "author": "owner", "source": "thread",
        "body": "order a haybale today", "now": NOW,
    })
    assert "hay bale" in mapped["pieces"][0]["text"]
    code, status = call(base, "POST", "/api/messages", {
        "message_id": "status", "thread_id": "growth", "author": "owner", "source": "thread",
        "body": "What's the status?", "now": NOW,
    })
    assert {"milestone", "state", "last_proof", "next_step", "forecast_date"} <= set(status["status"][0])
    call(base, "POST", "/api/messages", {
        "message_id": "hay-item", "thread_id": "growth", "author": "owner", "source": "thread",
        "body": "alpha hay barn supplies", "now": NOW,
    })
    item = next(row for row in call(base, "GET", "/api/inbox")[1] if row["workspace"] == "haybarn")
    code, refused = call(base, "POST", f"/api/inbox/{item['id']}/done", {
        "proof_ref": "run-1", "proof_by": "hands", "worker": "hands",
    })
    assert code == 409 and "worker" in refused["error"]
    assert call(base, "GET", "/api/inbox")[1][0]["status"] != "done" or all(
        row["status"] != "done" or row["proof_by"] != "hands" for row in call(base, "GET", "/api/inbox")[1]
    )
    with pytest.raises(sqlite3.Error):
        studio.unit.conn.execute(
            "UPDATE inbox_items SET status = 'done', proof_ref = 'x', proof_by = 'a', worker = 'w' WHERE id = ?",
            (item["id"],),
        )
    code, done = call(base, "POST", f"/api/inbox/{item['id']}/done", {
        "proof_ref": "run-1", "proof_by": "reviewer", "worker": "hands",
    })
    assert code == 200
    assert next(row["status"] for row in call(base, "GET", "/api/inbox")[1] if row["id"] == item["id"]) == "done"
    with pytest.raises(sqlite3.Error):
        studio.unit.conn.execute(
            "INSERT INTO inbox_items (id, kind, text, status, source_message_ids) VALUES ('sneak', 'note', 'no', 'done', '[\"x\"]')"
        )


def test_splitter_reruns_a_dropped_sentence():
    calls = {"n": 0}

    def model(text: str):
        calls["n"] += 1
        if calls["n"] == 1:
            return [{"text": "First stays.", "kind": "note"}]
        return [{"text": text, "kind": "note"}]

    pieces = split_message("First stays. Second was dropped.", {}, model)
    assert calls["n"] == 2
    assert "Second was dropped." in pieces[0]["text"]
    with pytest.raises(ValueError):
        split_message("Hello there.", {}, lambda _text: [{"text": "Hello there.", "kind": "not-a-kind"}])


def test_plist_points_at_the_cli():
    plist = plistlib.loads((ROOT / "launchd" / "com.studio.intake.plist").read_bytes())
    assert plist["Label"] == "com.studio.intake"
    assert "orchestrator.cli" in plist["ProgramArguments"]
    assert (ROOT / "orchestrator" / "cli.py").exists()
    assert len((ROOT / "launchd" / "com.studio.intake.plist").read_text().splitlines()) < 300
