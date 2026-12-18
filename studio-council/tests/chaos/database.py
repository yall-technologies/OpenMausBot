"""Close the studio database on a live request, then open it again."""

import sqlite3

from orchestrator.chaos import probe_database


def closed_query_fails() -> sqlite3.ProgrammingError:
    conn = sqlite3.connect(":memory:")
    conn.close()
    try:
        conn.execute("SELECT 1")
    except sqlite3.ProgrammingError as exc:
        return exc
    raise AssertionError("a closed database accepted a query")


def run(studio) -> dict:
    witness = closed_query_fails()
    result = probe_database(studio)
    if type(witness).__name__ != "ProgrammingError":
        raise RuntimeError("expected ProgrammingError")
    if not result["recovered"] or "Traceback" in result["message"]:
        raise RuntimeError(result["message"])
    if result["error_type"] not in {"ProgrammingError", "OperationalError"}:
        raise RuntimeError(result["error_type"])
    return result
