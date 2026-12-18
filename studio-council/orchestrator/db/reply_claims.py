"""One job: claim one answer and read the open questions."""


def claim(conn, message_id: str, bot: str, claimed_at: str) -> bool:
    existing = conn.execute("SELECT bot FROM reply_claims WHERE message_id = ?", (message_id,)).fetchone()
    if existing is not None:
        return False
    conn.execute(
        "INSERT INTO reply_claims (message_id, bot, claimed_at, state) VALUES (?, ?, ?, 'holding')",
        (message_id, bot, claimed_at),
    )
    return True


def claim_row(conn, message_id: str):
    return conn.execute("SELECT * FROM reply_claims WHERE message_id = ?", (message_id,)).fetchone()


def set_claim(conn, message_id: str, state: str, reply_id: str | None) -> None:
    conn.execute(
        "UPDATE reply_claims SET state = ?, reply_id = ? WHERE message_id = ?",
        (state, reply_id, message_id),
    )


def open_questions(conn) -> list:
    return list(conn.execute(
        "SELECT id, text FROM questions_asked WHERE answer IS NULL ORDER BY asked_at, id"
    ))


def answer_question(conn, row_id: str, answer: str) -> None:
    conn.execute("UPDATE questions_asked SET answer = ? WHERE id = ?", (answer, row_id))


def insert_question(conn, row_id: str, text: str, asked_at: str) -> None:
    conn.execute(
        "INSERT INTO questions_asked (id, text, asked_at) VALUES (?, ?, ?)",
        (row_id, text, asked_at),
    )


def drops(conn) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM reply_claims WHERE state = 'cancelled'"
    ).fetchone()[0]
