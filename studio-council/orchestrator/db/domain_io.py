"""One job: write the cost-watch row for a domain purchase."""


def watch(conn, order_id: str, renewal: str) -> None:
    conn.execute(
        "INSERT INTO cost_watch (id, order_id, renewal, confirmed) VALUES (?, ?, ?, 0)",
        ("watch-" + order_id, order_id, renewal),
    )


def row(conn, order_id: str):
    return conn.execute(
        "SELECT order_id, renewal, confirmed FROM cost_watch WHERE order_id = ?",
        (order_id,),
    ).fetchone()


def confirm(conn, order_id: str, confirmed: bool) -> None:
    conn.execute(
        "UPDATE cost_watch SET confirmed = ? WHERE order_id = ?",
        (1 if confirmed else 0, order_id),
    )
