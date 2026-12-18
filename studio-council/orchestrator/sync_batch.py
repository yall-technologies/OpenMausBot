"""A local write queues an outbox row. A replay ignores a version that is not newer."""

import argparse
import json
from pathlib import Path

from orchestrator.db.ids import new_id
from orchestrator.db.sync_store import chatter_count, coverage, enqueue, line15, reading, replay_from_start, save_chatter, save_day, save_digest, save_reading, save_split
from orchestrator.db.unit import open_db
from orchestrator.supabase_sync import sync_once


COPIED = (
    "workspaces", "milestones", "reviews", "checks", "escalations", "playbooks",
    "procedures", "decision_log", "releases", "organizational_memory", "forecasts", "task_actuals",
)


def write_copied(conn, table: str, row_id: str, version: int, payload: dict) -> None:
    enqueue(conn, table, row_id, version, payload)


def replay(conn, transport=None) -> dict:
    return sync_once(conn, transport)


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="orchestrator.sync_batch")
    parser.add_argument("--db", required=True)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args(argv)
    def offline(_rows):
        raise ConnectionError("offline")

    conn = open_db(Path(args.db))
    try:
        result = sync_once(conn, transport=offline if args.offline else None)
    finally:
        conn.close()
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
