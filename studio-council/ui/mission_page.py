"""The Mission Control page, drawn from tracker.db rows."""

import json
from html import escape
from pathlib import Path

from orchestrator.bot_route import COUNCILS
from orchestrator.db import mission_io
from orchestrator.intake import read_result
from ui.mission_control import render

STYLE = """
body{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f6f6f4;color:#1d1d1b}
main{max-width:1100px;margin:0 auto;padding:24px}
h1{font-size:24px;margin:0 0 16px}h2{font-size:17px;margin:28px 0 8px}
.cards{display:flex;flex-wrap:wrap;gap:12px}.card{background:#fff;border:1px solid #ddd;border-radius:8px;padding:10px 16px}
.card b{display:block;font-size:22px}
table{width:100%;border-collapse:collapse;background:#fff}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #e5e5e5;vertical-align:top}
pre{white-space:pre-wrap;margin:4px 0;font:inherit}.failed{color:#a32020}.muted{color:#666}
textarea{width:100%;min-height:80px;font:inherit;box-sizing:border-box}select,button{font:inherit;padding:4px 10px}
"""


def snapshot(conn) -> dict:
    events = mission_io.recent_events(conn)
    for event in events:
        payload = Path(event["payload_path"])
        event["message"] = payload.read_text() if payload.is_file() else ""
        event["reply"] = read_result(event["result_path"])
    return {
        "paused": mission_io.is_paused(conn),
        "counts": mission_io.event_counts(conn),
        "totals": mission_io.turn_totals(conn),
        "events": events,
        "turns": mission_io.recent_turns(conn),
        "workspaces": mission_io.workspaces(conn),
        "inbox": mission_io.inbox(conn),
        "gates": mission_io.gates(conn),
        "ledger": mission_io.ledger_count(conn),
    }


def _cell(value) -> str:
    return escape("" if value is None else str(value))


def _table(rows: list[dict], columns: list[str], empty: str) -> str:
    if not rows:
        return f'<p class="muted">{escape(empty)}</p>'
    head = "".join(f"<th>{escape(name)}</th>" for name in columns)
    body = "".join("<tr>" + "".join(f"<td>{_cell(row.get(name))}</td>" for name in columns) + "</tr>" for row in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


def _shell(title: str, body: str, refresh: bool) -> str:
    meta = '<meta http-equiv="refresh" content="10">' if refresh else ""
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f"{meta}<title>{escape(title)}</title><style>{STYLE}</style></head><body><main>{body}</main></body></html>")


def _events(rows: list[dict]) -> str:
    if not rows:
        return '<p class="muted">No messages have been queued yet.</p>'
    out = ["<table><tr><th>Queued</th><th>Council</th><th>State</th><th>Message</th><th>Reply</th></tr>"]
    for row in rows:
        reply = row["reply"] or row["reason"] or ""
        out.append(f'<tr><td>{_cell(row["created_at"])}</td><td>{_cell(row["target_bot"])}</td>'
                   f'<td class="{_cell(row["state"])}">{_cell(row["state"])}</td><td><pre>{_cell(row["message"])}</pre></td>'
                   f"<td><pre>{_cell(reply)}</pre></td></tr>")
    return "".join(out) + "</table>"


def _turns(rows: list[dict]) -> str:
    if not rows:
        return '<p class="muted">No council turns yet.</p>'
    out = ["<table><tr><th>Started</th><th>Council</th><th>State</th><th>Stage</th><th>Calls</th><th>Tokens</th><th>Note</th></tr>"]
    for row in rows:
        note = row["error"] or row["gate"] or ""
        out.append(f'<tr><td><a href="/turn/{_cell(row["id"])}">{_cell(row["started_at"])}</a></td><td>{_cell(row["council"])}</td>'
                   f'<td class="{_cell(row["state"])}">{_cell(row["state"])}</td><td>{row["stage"]}</td><td>{row["calls"]}</td>'
                   f'<td>{row["prompt_tokens"] + row["completion_tokens"]}</td><td>{_cell(note)}</td></tr>')
    return "".join(out) + "</table>"


def page(data: dict, studio: Path, now: str) -> str:
    counts, totals = data["counts"], data["totals"]
    cards = [("Queued", counts.get("queued", 0)), ("Running", counts.get("claimed", 0)), ("Done", counts.get("done", 0)),
             ("Failed", counts.get("failed", 0)), ("Council turns", totals["turns"]), ("Model calls", totals["calls"]),
             ("Tokens", totals["tokens"]), ("Ledger rows", data["ledger"])]
    options = "".join(f'<option value="{name}">{name}</option>' for name in COUNCILS)
    paused = data["paused"]
    toggle = (f'<form method="post" action="/pause"><input type="hidden" name="paused" value="{0 if paused else 1}">'
              f'<span>Daemon is {"paused" if paused else "running"}.</span> <button>{"Resume" if paused else "Pause all"}</button></form>')
    ask = ('<form method="post" action="/ask"><label for="bot">Council</label> '
           f'<select id="bot" name="bot">{options}</select><br><label for="text">Message</label>'
           '<textarea id="text" name="text" required></textarea><button>Send to council</button></form>')
    daily = render(studio, now) if (studio / "reports" / "daily" / f"{now[:10]}.json").is_file() else '<p class="muted">No daily report for today.</p>'
    body = "".join([
        "<h1>Mission Control</h1>", '<p><a href="/">Refresh</a></p>',
        '<div class="cards">', *(f'<div class="card"><b>{value}</b>{name}</div>' for name, value in cards), "</div>",
        f"<div>{toggle}</div>",
        "<h2>Ask a council</h2>", ask,
        "<h2>Messages</h2>", _events(data["events"]),
        "<h2>Council turns</h2>", _turns(data["turns"]),
        "<h2>Workspaces</h2>", _table(data["workspaces"], ["slug", "title", "state", "deadline"], "No workspaces yet."),
        "<h2>Inbox</h2>", _table(data["inbox"], ["kind", "text", "status", "workspace"], "The inbox is empty."),
        "<h2>Gate runs</h2>", _table(data["gates"], ["command", "exit_code", "failure_signature", "created_at"], "No gate runs yet."),
        "<h2>Daily report</h2>", daily,
    ])
    return _shell("Mission Control", body, False)


def turn_page(turn_id: str, stages: list[dict]) -> str:
    rows = []
    for row in stages:
        output = row["output"] or ""
        try:
            output = json.dumps(json.loads(output), indent=2, ensure_ascii=False)
        except json.JSONDecodeError:
            pass
        rows.append(f'<h2>Stage {row["stage"]} · {_cell(row["seat"])} · {_cell(row["model"])}</h2><pre>{_cell(output)}</pre>')
    body = f'<p><a href="/">Back</a></p><h1>Council turn</h1><p class="muted">{_cell(turn_id)}</p>' + ("".join(rows) or "<p>No stages stored yet.</p>")
    return _shell("Council turn", body, True)
