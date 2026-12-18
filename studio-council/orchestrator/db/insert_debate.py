"""Store one debate effect and the two positions of a lens."""

import sqlite3


def insert_effect(conn: sqlite3.Connection, row_id: str, council: str, task_kind: str, changed: int, survived: int, proved_right: int) -> None:
    conn.execute(
        "INSERT INTO debate_effects (id, council, task_kind, changed, survived, proved_right) VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, council, task_kind, changed, survived, proved_right),
    )


def insert_positions(conn: sqlite3.Connection, turn_id: str, council: str, seat: str, stage1: str, stage3: str) -> None:
    if not stage1 or not stage3:
        raise ValueError("a lens stores both positions")
    conn.execute(
        "INSERT INTO debate_positions (turn_id, council, seat, stage1_position, stage3_position) VALUES (?, ?, ?, ?, ?)",
        (turn_id, council, seat, stage1, stage3),
    )
