"""One job: read and write conduct rows and the daily-report views."""

import json
from pathlib import Path


def insert_event(conn, row_id: str, e_code: str, bot: str, job: str, what_next: str) -> None:
    conn.execute(
        "INSERT INTO conduct_events (id, e_code, bot, job, what_next) VALUES (?, ?, ?, ?, ?)",
        (row_id, e_code, bot, job, what_next),
    )


def event_counts(conn) -> list:
    return list(conn.execute(
        "SELECT e_code, COUNT(*) AS n FROM conduct_events GROUP BY e_code ORDER BY n DESC, e_code"
    ))


def view_count(conn, name: str) -> int | None:
    allowed = {"v_open_complaints", "v_cause_counts", "v_improvement_status", "v_recall_counts"}
    if name not in allowed:
        return None
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'view' AND name = ?",
        (name,),
    ).fetchone()
    if row is None:
        return None
    return conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]


def open_complaint_words(conn) -> str:
    row = conn.execute(
        "SELECT id FROM v_open_complaints ORDER BY times_said DESC, id LIMIT 1"
    ).fetchone()
    return "nothing" if row is None else row["id"]


def cause_counts(conn) -> dict:
    return {row["tag"]: row["n"] for row in conn.execute("SELECT tag, n FROM v_cause_counts")}


def improvement_counts(conn) -> dict:
    return {row["status"]: row["n"] for row in conn.execute("SELECT status, n FROM v_improvement_status")}


def recall_rate(conn) -> tuple[int, int]:
    row = conn.execute("SELECT hits, n FROM v_recall_counts").fetchone()
    hits = row["hits"] or 0
    return hits, row["n"]


def broken_loops(conn) -> list[str]:
    return [row["id"] for row in conn.execute("SELECT id FROM loops WHERE state = 'broken'")]


def current_statement(conn, topic: str):
    return conn.execute(
        "SELECT id, statement FROM owner_ledger WHERE topic = ? AND valid_to IS NULL",
        (topic,),
    ).fetchone()


def brief_cites(conn, title: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM briefs WHERE instr(body, ?) > 0 OR instr(owner_words, ?) > 0",
        (title, title),
    ).fetchone() is not None


def stage_value(conn) -> str:
    row = conn.execute("SELECT value FROM system_controls WHERE key = 'stage'").fetchone()
    return "1" if row is None else row["value"]


def complaint_ids(conn) -> list[str]:
    return [row["id"] for row in conn.execute("SELECT id FROM complaints WHERE times_said >= 3")]


def unknown_share(conn, since: str) -> float:
    rows = conn.execute("SELECT tag FROM root_causes WHERE created_at >= ?", (since,)).fetchall()
    if not rows:
        return 0.0
    return sum(row["tag"] == "unknown" for row in rows) / len(rows)


def repeated_causes(conn, since: str) -> list:
    return list(conn.execute(
        "SELECT tag, role, COUNT(*) AS n FROM root_causes WHERE created_at >= ?"
        " GROUP BY tag, role HAVING COUNT(*) >= 3",
        (since,),
    ))


def reverted_twice(conn) -> list:
    return list(conn.execute(
        "SELECT root_cause_id FROM improvements WHERE status = 'reverted' AND root_cause_id IS NOT NULL"
        " GROUP BY root_cause_id HAVING COUNT(*) >= 2"
    ))


def full_scores(conn) -> list:
    return list(conn.execute(
        "SELECT passed, total, created_at FROM eval_runs WHERE suite = 'full' ORDER BY created_at"
    ))


def verdicts(conn) -> list[str]:
    return [row["verdict"] for row in conn.execute("SELECT verdict FROM owner_verdicts ORDER BY created_at")]


def recall_since(conn, since: str) -> tuple[int, int]:
    row = conn.execute(
        "SELECT SUM(CASE WHEN outcome = 'hit' THEN 1 ELSE 0 END) AS hits, COUNT(*) AS n"
        " FROM recall_log WHERE judged_at >= ?",
        (since,),
    ).fetchone()
    return (row["hits"] or 0), row["n"]


def step_days(conn) -> list:
    return list(conn.execute(
        "SELECT substr(started_at, 1, 10) AS day,"
        " SUM(CASE WHEN status IN ('skipped', 'out_of_order') THEN 1 ELSE 0 END) AS bad,"
        " COUNT(*) AS n FROM step_runs GROUP BY substr(started_at, 1, 10) ORDER BY day"
    ))


def owner_questions(conn) -> list[str]:
    return [row["text"] for row in conn.execute(
        "SELECT text FROM transcript_turns WHERE speaker = 'owner' AND instr(text, '?') > 0 ORDER BY said_at"
    )]


def bluff_rate(conn) -> tuple[int, int]:
    bluffs = conn.execute("SELECT COUNT(*) FROM conduct_events WHERE e_code = 'E-5'").fetchone()[0]
    replies = conn.execute(
        "SELECT COUNT(*) FROM transcript_turns WHERE speaker != 'owner'"
    ).fetchone()[0]
    return bluffs, replies


def cap_lines(studio_root: Path) -> int:
    path = studio_root / "control" / "report.json"
    if not path.is_file():
        path = Path(__file__).resolve().parents[2] / "control" / "report.json"
    return int(json.loads(path.read_text())["cap_lines"])
