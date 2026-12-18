"""One owner_defaults row for a question the Owner left open."""

from orchestrator.db.default_io import insert_default
from orchestrator.db.ids import new_id


def record(conn, question: str, choice: str, why: str, undoable: bool, change_word: str) -> str:
    piece_id = new_id()
    insert_default(conn, piece_id, question, choice, why, 1 if undoable else 0, change_word, "applied")
    return piece_id
