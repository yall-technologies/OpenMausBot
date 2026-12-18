"""One job: record model spend and add it up."""


def record(conn, call_id: str, tenant_id: str, app_slug: str, cost_cents: int) -> None:
    conn.execute(
        "INSERT INTO model_calls (id, tenant_id, app_slug, cost_cents) VALUES (?, ?, ?, ?)",
        (call_id, tenant_id, app_slug, cost_cents),
    )


def by_tenant_app(conn) -> list:
    return conn.execute(
        "SELECT tenant_id, app_slug, SUM(cost_cents) FROM model_calls GROUP BY tenant_id, app_slug ORDER BY tenant_id, app_slug"
    ).fetchall()
