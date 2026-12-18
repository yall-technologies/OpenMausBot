"""One barn workspace so the operator page has rows to read."""

import sqlite3
from pathlib import Path

from orchestrator.db.andy_io import insert_lesson
from orchestrator.db.ids import new_id
from orchestrator.db.insert_workspace import insert_workspace

LESSONS = (
    ("Reorder before empty", "Flag a barn item before the count hits zero.", 10),
    ("One notification", "A low stock line creates one notification row.", 9),
    ("Membership first", "Read horsegpt.barn_members before listing stock.", 8),
    ("No new login", "The supplies module uses the login that already exists.", 7),
    ("Undo the migration", "Every column change has a matching undo file.", 6),
    ("Old note", "This sixth lesson must not be in the top five.", 1),
)


def seed_demo(conn: sqlite3.Connection, work_root: Path) -> None:
    if conn.execute("SELECT 1 FROM workspaces WHERE slug = 'barn'").fetchone() is None:
        insert_workspace(
            conn, "barn", "Barn supplies", "Stock per barn",
            str(work_root / "demo"), "studio/barn", "2026-12-18T00:00:00Z",
        )
    if conn.execute("SELECT count(*) FROM organizational_memory").fetchone()[0] == 0:
        for title, body, uses in LESSONS:
            insert_lesson(conn, title, body, uses, "2026-12-18T00:00:00Z")
    if conn.execute("SELECT count(*) FROM plan_nodes WHERE workspace = 'barn'").fetchone()[0] == 0:
        for council, title in (("engineering", "Stock module"), ("growth", "First-week promise")):
            conn.execute(
                "INSERT INTO plan_nodes (id, level, workspace, title, council) VALUES (?, 'task', 'barn', ?, ?)",
                (new_id(), title, council),
            )
