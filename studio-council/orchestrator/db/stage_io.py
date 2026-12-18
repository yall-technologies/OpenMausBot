"""One job: read the rows a stage readiness check needs."""


def role(conn, specialist: str) -> bool:
    return conn.execute("SELECT 1 FROM stage_roles WHERE specialist = ?", (specialist,)).fetchone() is not None


def procedure(conn, specialist: str) -> bool:
    return conn.execute("SELECT 1 FROM procedures WHERE kind = ?", (specialist,)).fetchone() is not None


def loop_or_check(conn, specialist: str) -> bool:
    loop = conn.execute("SELECT 1 FROM loops WHERE id = ?", (specialist,)).fetchone()
    return loop is not None


def source_connected(conn, specialist: str) -> bool:
    row = conn.execute("SELECT connected FROM stage_sources WHERE specialist = ?", (specialist,)).fetchone()
    return bool(row and row[0] == 1)
