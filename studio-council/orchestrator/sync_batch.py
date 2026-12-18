"""A local write queues an outbox row. A replay ignores a version that is not newer."""

from orchestrator.db.ids import new_id
from orchestrator.db.sync_store import apply_batch, chatter_count, coverage, enqueue, line15, mark_sent, pending, reading, replay_from_start, save_chatter, save_day, save_digest, save_reading, save_split


COPIED = (
    "workspaces", "milestones", "reviews", "checks", "escalations", "playbooks",
    "procedures", "decision_log", "releases", "organizational_memory", "forecasts", "task_actuals",
)


def write_copied(conn, table: str, row_id: str, version: int, payload: dict) -> None:
    enqueue(conn, table, row_id, version, payload)


def replay(conn, network: bool) -> dict:
    batch = pending(conn)
    if not network:
        return {"applied": 0, "waiting": [row["seq"] for row in batch]}
    changed = apply_batch(conn, batch)
    for row in batch:
        mark_sent(conn, row["seq"])
    return {"applied": changed, "order": [row["seq"] for row in batch]}


def compare_digests(studio, table: str, local_digest: str, cloud_digest: str) -> str | None:
    save_digest(studio.unit.conn, table, local_digest, cloud_digest)
    if local_digest == cloud_digest:
        return None
    replay_from_start(studio.unit.conn, table)
    item = new_id()
    studio.inbox.file_item(item, "bug", f"Broken {table} digest", None, [f"digest:{table}"])
    return item


def require_profile(header: str | None) -> None:
    if header != "wheel":
        raise ValueError("a call without the wheel profile header misses")


def report_lines(conn) -> dict:
    days = line15(conn)
    heard_ahead = ""
    if len(days) >= 7 and all(row["heard"] > row["shipped"] for row in days[:7]):
        heard_ahead = "Heard is running ahead of shipped."
    messages = sum(row["messages"] for row in days) or 1
    gear2 = sum(row["gear2"] for row in days)
    threshold = 30
    if gear2 * 7 > messages:
        threshold = 45
    return {
        "line15": days,
        "line14": chatter_count(conn),
        "coverage": coverage(conn),
        "reading": reading(conn),
        "heard_ahead": heard_ahead,
        "threshold": threshold,
    }


def seed_report(conn, day: dict, splits: list[tuple], readings: list[tuple], chatter_rows: list[tuple]) -> None:
    save_day(conn, day)
    for message_id, sentences, landed in splits:
        save_split(conn, message_id, sentences, landed)
    for row_id, kind, wrong in readings:
        save_reading(conn, row_id, kind, wrong)
    for row_id, has_result in chatter_rows:
        save_chatter(conn, row_id, has_result)
