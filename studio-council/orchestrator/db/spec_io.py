"""One job: store and read the current spec row."""


def count(conn, piece: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM spec_rows WHERE piece = ?", (piece,)).fetchone()[0]


def replace(conn, piece: str, body: str, source_line: int, row_id: str) -> None:
    conn.execute("UPDATE spec_rows SET valid_to = 'closed' WHERE piece = ? AND valid_to IS NULL", (piece,))
    conn.execute(
        "INSERT INTO spec_rows (id, piece, body, source_line) VALUES (?, ?, ?, ?)",
        (row_id, piece, body, source_line),
    )


def current(conn, piece: str):
    return conn.execute(
        "SELECT body, source_line FROM spec_rows WHERE piece = ? AND valid_to IS NULL",
        (piece,),
    ).fetchone()
