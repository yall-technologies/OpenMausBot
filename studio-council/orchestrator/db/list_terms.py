"""Read heard-as terms in longest-first order."""

import sqlite3

from orchestrator.db.cell import cell


def list_terms(conn: sqlite3.Connection) -> list[tuple]:
    rows = conn.execute("SELECT heard, means, state FROM owner_terms").fetchall()
    terms = [(cell(row, "heard", 0), cell(row, "means", 1), cell(row, "state", 2) or "confirmed") for row in rows]
    return sorted(terms, key=lambda term: len(term[0]), reverse=True)
