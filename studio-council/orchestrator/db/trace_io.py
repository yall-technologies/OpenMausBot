"""One job: store and find spans that share a correlation id."""


def add(conn, span_id: str, correlation_id: str, kind: str, ref: str) -> None:
    conn.execute(
        "INSERT INTO trace_spans (id, correlation_id, kind, ref) VALUES (?, ?, ?, ?)",
        (span_id, correlation_id, kind, ref),
    )


def find(conn, correlation_id: str) -> list:
    return conn.execute(
        "SELECT kind, ref FROM trace_spans WHERE correlation_id = ? ORDER BY kind",
        (correlation_id,),
    ).fetchall()
