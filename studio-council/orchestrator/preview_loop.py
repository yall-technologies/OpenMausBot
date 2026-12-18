"""Preview after the inspector verdict. A note holds the deploy card until that item is closed."""

from datetime import datetime, timedelta

from orchestrator.db.ids import new_id
from orchestrator.db.preview_store import Preview

ANSWERS = ("yes", "note", "spoken")


def open_preview(studio, release_id: str, names: list[str], verdict_at: str | None, at: str) -> dict:
    if not verdict_at:
        raise ValueError("preview runs after the inspector verdict")
    if not names:
        raise ValueError("a preview needs a journey")
    Preview(studio.unit).open_after(release_id, names, verdict_at, at)
    return view(studio, release_id, at)


def answer_journey(studio, release_id: str, name: str, kind: str, note: str | None, at: str) -> dict:
    if kind not in ANSWERS:
        raise ValueError("answer yes, a typed note, or a spoken note")
    if kind != "yes" and not (note or "").strip():
        raise ValueError("a note needs words")
    item_id = None
    if kind != "yes":
        item_id = new_id()
        studio.inbox.file_item(item_id, "bug", f"preview note on {name}: {note}", None, [f"preview:{release_id}:{name}"])
    Preview(studio.unit).hold_answer(release_id, name, kind, note, item_id)
    Preview(studio.unit).release_if_all_yes(release_id)
    return view(studio, release_id, at)


def close_note(studio, release_id: str, item_id: str, proof_ref: str, proof_by: str, worker: str, at: str) -> dict:
    studio.inbox.complete(item_id, proof_ref, proof_by, worker)
    still_open = {row["id"] for row in studio.inbox.items() if row["status"] != "done"}
    Preview(studio.unit).advance_closed(release_id, still_open)
    return view(studio, release_id, at)


def view(studio, release_id: str, now: str) -> dict:
    store = Preview(studio.unit)
    state = store.state(release_id)
    lines = state["journeys"]
    if not state["released"] and not any(row["answer"] for row in lines):
        opened = datetime.fromisoformat(store.opened_at(release_id))
        if datetime.fromisoformat(now) - opened >= timedelta(days=1):
            store.mark_unwalked(release_id)
            state = store.state(release_id)
    walked = store.walked(release_id)
    if walked == "not_walked":
        label = "not_walked"
    elif state["released"]:
        label = "released"
    else:
        label = "held"
    return {
        "release": release_id,
        "state": label,
        "round": state["round"],
        "mark": "not walked" if label == "not_walked" else "",
        "lines": [
            {"name": row["journey"], "answer": row["answer"], "note": row["note"], "item_id": row["item_id"]}
            for row in lines
        ],
        "before_deploy": label != "released",
    }
