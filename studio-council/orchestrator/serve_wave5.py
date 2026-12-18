"""HTTP routes for the splitter, claims, desk, and plan checks."""

from pathlib import Path

from orchestrator.capability import key_loop, prove, request_ability, weekly
from orchestrator.claims import correct_version, guess_term, replace_statement, store_statement
from orchestrator.desk import desk_answer, gate_quote
from orchestrator.gate_docs import before_build
from orchestrator.make_ready import make_ready, record_miss
from orchestrator.paths import ROOT
from orchestrator.planner.dispatch import assign, clear_alt, half_buffer, queue_ready, slip_notices
from orchestrator.planner.impact import decide, load_csv, rank
from orchestrator.planner.plan_check import check_plan, rolling
from orchestrator.planner.premortem import finalize
from orchestrator.planner.ratio import next_forecast
from orchestrator.planner.scenarios import wake
from orchestrator.splitter import split_message
from orchestrator.stress_test import present
from orchestrator.targets import accept_approval, check_inboxes
from orchestrator.trail import record, trail_line
from night.flip_test import run_flip


def dispatch(path: str, payload: dict, app: dict):
    conn = app["conn"]
    if path == "/v1/split":
        return 200, split_message(conn, str(payload.get("text") or ""), area=str(payload.get("area") or "product"))
    if path == "/v1/claims":
        return 200, correct_version(str(payload.get("text") or ""))
    if path == "/v1/statements":
        if payload.get("old_id"):
            return 200, replace_statement(conn, str(payload.get("said_at") or ""), str(payload.get("body") or ""), str(payload["old_id"]))
        return 200, {"id": store_statement(conn, str(payload.get("said_at") or ""), str(payload.get("body") or ""), bool(payload.get("locked")))}
    if path == "/v1/guesses":
        return 200, guess_term(conn, str(payload.get("term") or ""), str(payload.get("reading") or ""))
    if path == "/v1/inboxes":
        return 200, check_inboxes(list(payload.get("inboxes") or []))
    if path == "/v1/approvals":
        return 200, accept_approval(str(payload.get("message") or ""), str(payload.get("owner_quote") or ""))
    if path == "/v1/flip":
        return 200, run_flip(conn, str(payload.get("question") or ""), str(payload.get("framed") or ""), str(payload.get("opposite") or ""))
    if path == "/v1/trail":
        record(conn, str(payload.get("item_id") or ""), list(payload.get("bots") or []))
        return 200, {"line": trail_line(conn, str(payload.get("item_id") or ""))}
    if path == "/v1/gate-docs":
        return 200, before_build(str(payload.get("kind") or "any"), list(payload.get("present") or []))
    if path == "/v1/stress":
        return 200, present(conn, str(payload.get("idea") or ""), payload.get("record"), list(payload.get("touched") or []))
    if path == "/v1/desk":
        answer = desk_answer(str(payload.get("question") or ""), list(payload.get("rows") or []))
        gate_quote(answer["quoted"], set(payload.get("wrong") or []))
        return 200, answer
    if path == "/v1/capabilities":
        name = str(payload.get("name") or "")
        if payload.get("weekly") is not None:
            return 200, weekly(conn, name, bool(payload.get("passed")))
        if payload.get("prove") is not None:
            return 200, prove(conn, name, bool(payload.get("passed")))
        return 200, request_ability(conn, name)
    if path == "/v1/keys/loop":
        return 200, {"trips": key_loop(conn, str(payload.get("today") or "2026-12-18"))}
    if path == "/v1/plans/check":
        return 200, check_plan(payload.get("plan") or {})
    if path == "/v1/plans/rolling":
        return 200, {"milestones": rolling(list(payload.get("milestones") or []))}
    if path == "/v1/plans/premortem":
        return 200, finalize(dict(payload.get("plan") or {}))
    if path == "/v1/plans/ready":
        return 200, {"queue": queue_ready(list(payload.get("tasks") or []))}
    if path == "/v1/plans/buffer":
        return 200, half_buffer(payload.get("milestone") or {})
    if path == "/v1/plans/lanes":
        return 200, assign(list(payload.get("rows") or []), dict(payload.get("lanes") or {}))
    if path == "/v1/plans/slip":
        return 200, {"briefs": slip_notices(str(payload.get("origin") or ""), list(payload.get("edges") or []), list(payload.get("briefs") or []))}
    if path == "/v1/plans/alt":
        return 200, clear_alt(list(payload.get("members") or []), str(payload.get("finished") or ""))
    if path == "/v1/plans/wake":
        return 200, wake(conn, str(payload.get("signal_id") or ""), str(payload.get("woken") or ""), str(payload.get("parked") or ""))
    if path == "/v1/make-ready":
        return 200, make_ready(payload.get("task") or {})
    if path == "/v1/promises/miss":
        return 200, record_miss(conn, str(payload.get("council") or ""), str(payload.get("week") or ""), str(payload.get("reason") or ""), str(payload.get("root_cause") or ""))
    if path == "/v1/forecasts/ratio":
        return 200, next_forecast(conn, str(payload.get("kind") or ""), float(payload.get("p50") or 0), float(payload.get("p80") or 0))
    if path == "/v1/impact":
        if payload.get("load"):
            source = payload["load"]
            text = (ROOT / "db" / "seeds" / "ripple_edges.csv").read_text() if source is True else Path(source).read_text()
            return 200, {"added": load_csv(conn, text)}
        if payload.get("text"):
            return 200, decide(str(payload.get("text") or ""), str(payload.get("waits") or ""), str(payload.get("date") or ""))
        return 200, {"ranking": rank(conn)}
    return None
