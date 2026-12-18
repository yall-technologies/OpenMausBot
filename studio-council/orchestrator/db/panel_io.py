"""One job: read the customer and money rows the panels show."""


def customers(conn) -> list:
    return conn.execute("SELECT id, name FROM customers ORDER BY id").fetchall()


def money(conn) -> list:
    return conn.execute("SELECT id, label, amount_cents FROM money_rows ORDER BY id").fetchall()
