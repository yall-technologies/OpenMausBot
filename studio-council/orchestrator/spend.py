"""One job: record a model call. Cost never stops the call."""

from orchestrator.db import spend_io


def call(conn, call_id: str, tenant_id: str, app_slug: str, cost_cents: int) -> dict:
    spend_io.record(conn, call_id, tenant_id, app_slug, cost_cents)
    return {"allowed": True, "cost_cents": cost_cents}
