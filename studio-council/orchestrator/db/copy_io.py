"""Find a phrase in memory, playbooks, and the route table."""

import sqlite3

from orchestrator.db.cell import cell


def memory_hits(conn, words: str) -> list[str]:
    rows = conn.execute(
        "SELECT id FROM organizational_memory WHERE instr(body, ?) > 0",
        (words,),
    ).fetchall()
    return [cell(row, "id", 0) for row in rows]


def playbook_hits(conn, words: str) -> list[str]:
    rows = conn.execute(
        "SELECT signature FROM playbooks WHERE instr(fix_steps, ?) > 0 OR instr(detect, ?) > 0",
        (words, words),
    ).fetchall()
    return [cell(row, "signature", 0) for row in rows]


def procedure_hits(conn, words: str) -> list[str]:
    rows = conn.execute(
        "SELECT kind FROM procedures WHERE instr(steps_json, ?) > 0",
        (words,),
    ).fetchall()
    return [cell(row, "kind", 0) for row in rows]


def route_hits(conn, words: str) -> list[str]:
    rows = conn.execute(
        "SELECT model FROM routes WHERE instr(model, ?) > 0 OR instr(task_kind, ?) > 0 OR instr(source, ?) > 0",
        (words, words, words),
    ).fetchall()
    return [cell(row, "model", 0) for row in rows]
