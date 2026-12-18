"""One job: read and write loop_runs."""

import json
from datetime import datetime, timedelta
from pathlib import Path


def insert_run(conn, row: dict) -> None:
    conn.execute(
        "INSERT INTO loop_runs (id, loop_id, started_at, seconds, result, exit_code, output_path, item_id, tokens)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["id"], row["loop_id"], row["started_at"], row["seconds"], row["result"],
            row["exit_code"], row["output_path"], row.get("item_id"), row.get("tokens", 0),
        ),
    )


def runs_since(conn, loop_id: str, since: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM loop_runs WHERE loop_id = ? AND started_at >= ?",
        (loop_id, since),
    ).fetchone()[0]


def tracker_silent(conn, day: str) -> bool:
    work = conn.execute(
        "SELECT COUNT(*) FROM events WHERE substr(created_at, 1, 10) = ?",
        (day,),
    ).fetchone()[0]
    steps = conn.execute(
        "SELECT COUNT(*) FROM step_runs WHERE substr(started_at, 1, 10) = ?",
        (day,),
    ).fetchone()[0]
    return work > 0 and steps == 0


def missed_two(conn, studio: Path, now: str) -> list[str]:
    path = studio / "control" / "loops.json"
    if not path.is_file():
        return []
    moment = datetime.strptime(now, "%Y-%m-%d %H:%M:%S")
    missed = []
    for loop in json.loads(path.read_text()):
        if not loop.get("live"):
            continue
        window = moment - timedelta(minutes=int(loop["every_minutes"]) * 2)
        if runs_since(conn, loop["id"], window.strftime("%Y-%m-%d %H:%M:%S")) == 0:
            missed.append(loop["id"])
    return missed
