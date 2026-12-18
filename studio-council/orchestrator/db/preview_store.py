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

    def open_after(self, preview_id: str, journeys: list[str], verdict_at: str, opened_at: str) -> None:
        self.conn.execute(
            "INSERT INTO previews (id, mock_approved, released, round, opened_at, verdict_at) VALUES (?, 0, 0, 1, ?, ?)",
            (preview_id, opened_at, verdict_at),
        )
        for journey in journeys:
            self.conn.execute(
                "INSERT INTO preview_journeys (preview_id, journey, round) VALUES (?, ?, 1)",
                (preview_id, journey),
            )

    def hold_answer(self, preview_id: str, journey: str, answer: str, note: str | None, item_id: str | None) -> None:
        header = rows(self.conn, "SELECT round FROM previews WHERE id = ?", (preview_id,))[0]
        self.conn.execute(
            "UPDATE preview_journeys SET answer = ?, note = ?, item_id = ? WHERE preview_id = ? AND journey = ? AND round = ?",
            (answer, note, item_id, preview_id, journey, header["round"]),
        )

    def advance_closed(self, preview_id: str, still_open: set[str]) -> None:
        header = rows(self.conn, "SELECT * FROM previews WHERE id = ?", (preview_id,))[0]
        current = header["round"]
        rows_now = rows(
            self.conn,
            "SELECT * FROM preview_journeys WHERE preview_id = ? AND round = ?",
            (preview_id, current),
        )
        if any(row["item_id"] in still_open for row in rows_now if row["item_id"]):
            return
        changed = [row for row in rows_now if row["answer"] not in {None, "yes"}]
        if not changed:
            self.conn.execute("UPDATE previews SET released = 1 WHERE id = ?", (preview_id,))
            return
        nxt = current + 1
        self.conn.execute("UPDATE previews SET round = ? WHERE id = ?", (nxt, preview_id))
        for row in changed:
            self.conn.execute(
                "INSERT INTO preview_journeys (preview_id, journey, round) VALUES (?, ?, ?)",
                (preview_id, row["journey"], nxt),
            )

    def release_if_all_yes(self, preview_id: str) -> None:
        header = rows(self.conn, "SELECT round FROM previews WHERE id = ?", (preview_id,))[0]
        rows_now = rows(
            self.conn,
            "SELECT answer FROM preview_journeys WHERE preview_id = ? AND round = ?",
            (preview_id, header["round"]),
        )
        if rows_now and all(row["answer"] == "yes" for row in rows_now):
            self.conn.execute("UPDATE previews SET released = 1 WHERE id = ?", (preview_id,))

    def mark_unwalked(self, preview_id: str) -> None:
        self.conn.execute("UPDATE previews SET walked = 'not_walked' WHERE id = ?", (preview_id,))

    def opened_at(self, preview_id: str) -> str:
        return rows(self.conn, "SELECT opened_at FROM previews WHERE id = ?", (preview_id,))[0]["opened_at"]

    def walked(self, preview_id: str) -> str | None:
        return rows(self.conn, "SELECT walked FROM previews WHERE id = ?", (preview_id,))[0]["walked"]
