"""One job: write and score shadow_runs rows."""

from orchestrator.db.ids import new_id


def insert_shadow(conn, *, improvement_id: str, message_id: str, live_result: str, shadow_result: str, now: str) -> str:
    shadow_id = new_id()
    conn.execute(
        "INSERT INTO shadow_runs (id, improvement_id, message_id, live_result, shadow_result, ran_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (shadow_id, improvement_id, message_id, live_result, shadow_result, now),
    )
    return shadow_id


def rows_for(conn, improvement_id: str) -> list:
    return list(conn.execute(
        "SELECT live_result, shadow_result FROM shadow_runs WHERE improvement_id = ?",
        (improvement_id,),
    ))


def shadow_won(conn, improvement_id: str) -> bool:
    rows = rows_for(conn, improvement_id)
    if not rows:
        return False
    live_hits = sum(row["live_result"] == "hit" for row in rows)
    shadow_hits = sum(row["shadow_result"] == "hit" for row in rows)
    return shadow_hits >= live_hits
