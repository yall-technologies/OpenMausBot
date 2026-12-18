"""Andy's packet and the stored intent."""

import json

from orchestrator.db.andy_io import councils_for, insert_intent, top_lessons, workspace_row
from orchestrator.db.tx import transaction
from orchestrator.intent_check import IntentError, read_intent, validate_intent


def andy_packet(conn, owner_text: str, workspace: str) -> dict:
    text = owner_text.strip()
    if not text:
        raise IntentError("owner text is required")
    row = workspace_row(conn, workspace)
    if row is None:
        raise IntentError(f"no workspace {workspace}")
    lessons = [
        {"id": item["id"], "title": item["title"], "body": item["body"]}
        for item in top_lessons(conn, 5)
    ]
    return {
        "owner_text": {"text": text, "mark": "source material"},
        "workspace": {
            "slug": row["slug"],
            "title": row["title"],
            "summary": row["summary"],
            "state": row["state"],
            "path": row["path"],
            "branch": row["branch"],
        },
        "lessons": lessons,
        "roles": councils_for(conn, workspace),
    }


def store_intent(conn, text: str, inbox_id: str) -> dict:
    if not inbox_id.strip():
        raise IntentError("inbox_id is required")
    intent = read_intent(text, inbox_id)
    validate_intent(intent)
    with transaction(conn):
        row_id = insert_intent(conn, inbox_id, json.dumps(intent), "2026-12-18T00:00:00Z")
    intent["id"] = row_id
    return intent
