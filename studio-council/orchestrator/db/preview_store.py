"""The preview stays open until every current journey is yes. A mock approval does not skip it."""

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows


class Preview:
    def __init__(self, unit):
        self.conn = unit.conn

    def open(self, journeys: list[str], mock_approved: bool) -> str:
        preview_id = new_id()
        self.conn.execute(
            "INSERT INTO previews (id, mock_approved, released, round) VALUES (?, ?, 0, 1)",
            (preview_id, 1 if mock_approved else 0),
        )
        for journey in journeys:
            self.conn.execute(
                "INSERT INTO preview_journeys (preview_id, journey, round) VALUES (?, ?, 1)",
                (preview_id, journey),
            )
        return preview_id

    def state(self, preview_id: str) -> dict:
        header = rows(self.conn, "SELECT * FROM previews WHERE id = ?", (preview_id,))[0]
        current = header["round"]
        journeys = rows(
            self.conn,
            "SELECT * FROM preview_journeys WHERE preview_id = ? AND round = ? ORDER BY journey",
            (preview_id, current),
        )
        return {"id": preview_id, "released": bool(header["released"]), "mock_approved": bool(header["mock_approved"]), "round": current, "journeys": journeys}

    def react(self, preview_id: str, journey: str, answer: str, note: str | None = None) -> dict:
        header = rows(self.conn, "SELECT * FROM previews WHERE id = ?", (preview_id,))[0]
        if header["released"]:
            return self.state(preview_id)
        current = header["round"]
        if answer == "yes":
            self.conn.execute(
                "UPDATE preview_journeys SET answer = 'yes' WHERE preview_id = ? AND journey = ? AND round = ?",
                (preview_id, journey, current),
            )
        else:
            self.conn.execute(
                "UPDATE preview_journeys SET answer = 'note', note = ? WHERE preview_id = ? AND journey = ? AND round = ?",
                (note or "", preview_id, journey, current),
            )
        rows_now = rows(
            self.conn,
            "SELECT * FROM preview_journeys WHERE preview_id = ? AND round = ?",
            (preview_id, current),
        )
        if rows_now and all(row["answer"] == "yes" for row in rows_now):
            self.conn.execute("UPDATE previews SET released = 1 WHERE id = ?", (preview_id,))
        elif any(row["answer"] == "note" for row in rows_now) and all(row["answer"] for row in rows_now):
            nxt = current + 1
            self.conn.execute("UPDATE previews SET round = ? WHERE id = ?", (nxt, preview_id))
            for row in rows_now:
                if row["answer"] == "note":
                    self.conn.execute(
                        "INSERT INTO preview_journeys (preview_id, journey, round) VALUES (?, ?, ?)",
                        (preview_id, row["journey"], nxt),
                    )
        return self.state(preview_id)
