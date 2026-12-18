"""One job: read the transactions the scoreboard adds up."""


def transactions(conn) -> list:
    return conn.execute("SELECT id, kind, amount_cents FROM transactions ORDER BY id").fetchall()


def node_ids(conn) -> set[str]:
    return {row[0] for row in conn.execute("SELECT node_id FROM kpi_values")}
