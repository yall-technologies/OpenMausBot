"""One job: read and write trade facts and the one setup card."""


def fact_count(conn, trade: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM trade_facts WHERE trade = ?", (trade,)).fetchone()[0]


def insert_fact(conn, row: dict) -> None:
    conn.execute(
        "INSERT INTO trade_facts (id, trade, claim, source, date_read) VALUES (?, ?, ?, ?, ?)",
        (row["id"], row["trade"], row["claim"], row["source"], row["date_read"]),
    )


def facts(conn, trade: str) -> list:
    return conn.execute(
        "SELECT id, claim FROM trade_facts WHERE trade = ? ORDER BY id", (trade,)
    ).fetchall()


def card_sent(conn, trade: str) -> bool:
    return conn.execute("SELECT 1 FROM trade_cards WHERE trade = ?", (trade,)).fetchone() is not None


def ask_card(conn, trade: str, asked_at: str) -> None:
    conn.execute("INSERT INTO trade_cards (trade, asked_at) VALUES (?, ?)", (trade, asked_at))
