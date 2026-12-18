"""Week-one sessions, the self-correction loop, abstain, and one question at a time."""

from datetime import datetime, timedelta
from pathlib import Path

from orchestrator.cloud_seats import MODELS
from orchestrator.db.ids import new_id
from orchestrator.db.part2_store import (
    asks, invites, mark_ask, replies, requests_for, save_ask, save_default, save_invite,
    save_reply, save_request, save_session, update_reply_grade,
)

FAMILY = ("ada", "ben", "cleo")
OTHERS = ("dina", "eli")
OWNER_ONLY = (
    "price", "name", "promise", "refund", "brand", "launch", "partner", "hire", "close",
)


def send_invites(conn, app: str, family: tuple[str, ...] | None = None, others: tuple[str, ...] | None = None) -> list[dict]:
    family_accounts = tuple(family) if family is not None else FAMILY
    other_accounts = tuple(others) if others is not None else OTHERS
    for seq, account in enumerate(family_accounts + other_accounts, start=1):
        save_invite(conn, new_id(), app, account, int(account in family_accounts), seq)
    return invites(conn, app)


def record_session(conn, app: str, journeys: list[str], stuck: str | None, words: str, tests: Path) -> dict:
    session_id = new_id()
    save_session(conn, session_id, app, ",".join(journeys), stuck, words)
    test_path = None
    request = None
    if stuck:
        tests.mkdir(parents=True, exist_ok=True)
        test_path = tests / f"test_{stuck}.py"
        test_path.write_text(f"def test_{stuck}_was_abandoned():\n    assert False\n")
        request = new_id()
        save_request(conn, request, session_id, stuck, f"stuck on {stuck}")
    return {"session": session_id, "test": str(test_path) if test_path else "", "requests": requests_for(conn, session_id)}


def intake_signal(studio, kind: str, reproduced: bool, fresh: bool, text: str) -> str | None:
    if kind not in {"complaint", "failed_journey", "wrong_answer", "promise_alert"}:
        raise ValueError("unknown signal")
    if not reproduced and not fresh:
        return None
    item = new_id()
    studio.inbox.file_item(item, "bug", text, None, [f"signal:{kind}"])
    return item


def correction_rates(noticed: int, slipped: int, fixed: int) -> str:
    return f"noticed {noticed} of {slipped}; fixed {fixed} of {slipped}"


def repair(studio, item: str, now: str) -> dict:
    found = [row for row in studio.inbox.items() if row["id"] == item]
    if not found or found[0]["status"] != "pending":
        return {"item": item, "path": [], "shipped": False}
    path = []
    studio.inbox.post(new_id(), "andy", f"N-01 triage {item}", "readback", now, None)
    path.append(f"N-01 {item}")
    save_request(studio.unit.conn, new_id(), item, "repair", f"N-05 request {item}")
    path.append(f"N-05 {item}")
    studio.inbox.post(new_id(), "owner", f"N-03 alert {item}", "readback", now, None)
    path.append(f"N-03 {item}")
    studio.inbox.complete(item, f"repair:{item}", "ada", "builder")
    path.append(f"B25 {item}")
    done = next(row for row in studio.inbox.items() if row["id"] == item)
    return {"item": item, "path": path, "shipped": done["status"] == "done"}


def reply_gate(conn, question: str, source: str | None, model: str) -> dict:
    if model not in MODELS:
        raise ValueError("reply model is not a council seat")
    if not source:
        item = new_id()
        row = {
            "id": item, "question": question, "source_row": None, "reply": "I do not know yet",
            "model": model, "graded_by": None, "wrong": 0,
        }
        save_reply(conn, row)
        return {"reply": row["reply"], "item": item, "abstain": True}
    save_reply(conn, {
        "id": new_id(), "question": question, "source_row": source, "reply": source,
        "model": model, "graded_by": None, "wrong": 0,
    })
    return {"reply": source, "item": None, "abstain": False}


def grade_night(conn, grader: str, expected: str) -> list[dict]:
    if grader not in MODELS:
        raise ValueError("grader is not a council seat")
    found = replies(conn)
    graded = []
    for row in found:
        if row["model"] == grader:
            raise ValueError("the nightly grade uses a different model")
        wrong = int(bool(row["reply"] != expected and row["source_row"]))
        update_reply_grade(conn, row["id"], grader, wrong)
        graded.append({"id": row["id"], "wrong": wrong, "graded_by": grader})
    return graded


def abstain_rate(conn) -> str:
    found = replies(conn)
    if not found:
        return "abstain 0"
    share = sum(1 for row in found if row["reply"] == "I do not know yet") / len(found)
    return f"abstain {share:.2f}"


def file_asks(conn, rows_in: list[dict]) -> None:
    for row in rows_in:
        save_ask(conn, row)


def next_question(conn, here: bool, now: str) -> dict:
    waiting = [row for row in asks(conn) if row["status"] == "waiting"]
    technical = [row for row in waiting if row["kind"] == "technical"]
    for row in technical:
        save_default(conn, row["id"], row["recommendation"] or "default")
        mark_ask(conn, row["id"], "defaulted", None, None, row["ask_count"])
    waiting = [row for row in asks(conn) if row["status"] == "waiting" and row["kind"] != "technical"]
    discarded = [row for row in asks(conn) if row["status"] == "discarded" and row["ask_count"] == 0]
    if here and discarded:
        row = discarded[0]
        mark_ask(conn, row["id"], "discarded", row["reason"], now, 1)
        return {"asked": row["id"], "line": f"You discarded {row['recommendation']}", "count": 1}
    if not waiting and not discarded:
        return {"asked": None, "line": "", "count": 0}
    if not here:
        nearest = _nearest(waiting)
        return {
            "asked": None,
            "line": f"{len(waiting)} waiting, nearest {nearest['deadline'] or 'none'}",
            "count": 1,
        }
    row = _nearest(waiting)
    mark_ask(conn, row["id"], "asked", None, now, row["ask_count"] + 1)
    return {"asked": row["id"], "line": f"{row['recommendation']}. {row['kind']}", "count": 1}


def park_old(conn, now: str) -> list[str]:
    moment = datetime.fromisoformat(now)
    parked = []
    for row in asks(conn):
        if row["status"] != "asked" or not row["asked_at"]:
            continue
        if row["owner_only"] or row["deadline"]:
            continue
        if moment - datetime.fromisoformat(row["asked_at"]) < timedelta(days=7):
            continue
        mark_ask(conn, row["id"], "parked", "unanswered for seven days", row["asked_at"], row["ask_count"])
        parked.append(row["id"])
    return parked


def close_done(conn, words: str) -> str:
    number = int(words.removeprefix("done ").strip())
    match = [row for row in asks(conn) if row["n"] == number]
    if not match:
        raise ValueError("no item with that number")
    mark_ask(conn, match[0]["id"], "done", None, match[0]["asked_at"], match[0]["ask_count"])
    return match[0]["id"]


def choose_way(ways: list[str]) -> dict:
    if "api" in ways:
        return {"way": "api", "card": None}
    if "browser" in ways:
        return {"way": "browser", "card": None}
    if ways == ["owner_session"]:
        return {"way": None, "card": "Create a key or service account"}
    raise ValueError("no way")


def _nearest(waiting: list[dict]) -> dict:
    dated = [row for row in waiting if row["deadline"]]
    if not dated:
        return waiting[0]
    return sorted(dated, key=lambda row: row["deadline"])[0]
