"""HTTP routes for the last Track 2 boxes."""

from orchestrator.autonomy import gates_at, must_check, record
from orchestrator.diff_gate import review as review_diff
from orchestrator.handoff import catch_promise, close_session, watchdog
from orchestrator.injection import read_page
from orchestrator.kpi import chain_sentence, check_item, require_chain, tie_break
from orchestrator.ladder_drill import report as ladder_report
from orchestrator.org_evolve import fire
from orchestrator.priority import order, unmet_date
from orchestrator.shrink import reread, shrink
from orchestrator.specialists import fail_within_five, load, match, one_proposal, require_verdicts, shrinks
from orchestrator.db.pass_io import insert_sample, note_finish, pass_rate
from orchestrator.db.tx import transaction


def dispatch(path: str, payload: dict, app: dict):
    conn = app["conn"]
    if path == "/v1/specialists/match":
        hits = match(str(payload.get("text") or ""), int(payload.get("stage") or 1))
        if payload.get("verdicts") is not None:
            require_verdicts(hits, dict(payload["verdicts"]))
        return 200, {"ids": [row["id"] for row in hits], "councils": [row["council"] for row in hits]}
    if path == "/v1/specialists/proposal":
        return 200, one_proposal(list(payload.get("playbooks") or [])) or {"proposals": 0}
    if path == "/v1/sessions/close":
        return 200, close_session(conn, str(payload.get("session_id") or ""), payload.get("handoff"), auto=bool(payload.get("auto")))
    if path == "/v1/commitments":
        caught = catch_promise(conn, str(payload.get("text") or ""), str(payload.get("who") or "andy"))
        return 200, caught or {"id": ""}
    if path == "/v1/commitments/watch":
        return 200, watchdog(conn, str(payload.get("now") or ""))
    if path == "/v1/diff":
        return 200, review_diff(conn, list(payload.get("files") or []), list(payload.get("expected") or []), str(payload.get("body") or ""), bool(payload.get("scratch")))
    if path == "/v1/shrink":
        store = {}
        result = shrink(list(payload.get("entries") or []), int(payload.get("used") or 0), int(payload.get("window") or 1), store)
        if payload.get("reread"):
            result["body"] = reread(str(payload["reread"]), store)
        return 200, result
    if path == "/v1/org":
        return 200, fire(conn, str(payload.get("trigger") or ""), list(payload.get("tasks") or []), int(payload.get("mini_apps") or 0), dict(payload.get("old") or {}))
    if path == "/v1/priority":
        if payload.get("cuts") is not None:
            return 200, {"line": unmet_date(list(payload["cuts"]))}
        return 200, {"order": [item["id"] for item in order(list(payload.get("items") or []))]}
    if path == "/v1/kpi":
        item = dict(payload.get("item") or {})
        check_item(item)
        if payload.get("call"):
            require_chain(str(payload["call"]), str(payload.get("child") or ""), str(payload.get("parent") or ""))
        ranked = tie_break(list(payload.get("items") or []))
        return 200, {"ok": True, "ranked": [row["id"] for row in ranked], "chain": chain_sentence(str(payload.get("child") or "activation"), str(payload.get("parent") or "paid conversion"))}
    if path == "/v1/ladder":
        return 200, ladder_report()
    if path == "/v1/injection":
        return 200, read_page(conn, str(payload.get("agent") or ""), str(payload.get("page") or ""))
    if path == "/v1/replans":
        return 200, note_finish(conn, str(payload.get("mission") or ""), str(payload.get("task") or ""))
    if path == "/v1/pass-rate":
        with transaction(conn):
            for sample in payload.get("samples") or []:
                insert_sample(conn, str(sample["seat"]), str(sample["kind"]), int(sample["passed"]))
        row = pass_rate(conn, str(payload.get("seat") or ""), str(payload.get("kind") or ""))
        return 200, {"seat": row["seat"], "kind": row["kind"], "rate": row["rate"]}
    if path == "/v1/autonomy":
        return 200, {"gates": list(gates_at(int(payload.get("level") or 1))), "check": must_check(int(payload.get("level") or 1), int(payload.get("index") or 0)), "next": record(int(payload.get("level") or 1), int(payload.get("clean") or 0), int(payload.get("failures") or 0), bool(payload.get("failed")))}
    if path == "/v1/specialists/fail":
        row = next(item for item in load() if item["id"] == payload["id"])
        return 200, fail_within_five(row, int(payload.get("uses") or 1))
    if path == "/v1/specialists/shrink":
        return 200, {"shrinks": shrinks(list(payload.get("before") or []), list(payload.get("after") or []))}
    return None
