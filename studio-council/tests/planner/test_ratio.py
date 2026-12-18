from orchestrator.make_ready import make_ready
from tests.live_http import Running


def test_make_ready_and_the_plan_ratio():
    with Running() as api:
        ready = make_ready({"days_out": 10, "missing_key": "posthog"})
        later = make_ready({"days_out": 20, "missing_key": "posthog"})
        miss, row = api.post("/v1/promises/miss", {"council": "engineering", "week": "2026-W51", "reason": "access", "root_cause": "the key was never granted"})
        bad, detail = api.post("/v1/promises/miss", {"council": "engineering", "week": "2026-W51", "reason": "vibes", "root_cause": "none"})
        conn = api.httpd.app["conn"]
        conn.execute("INSERT INTO promises (id, council, week, promised, done) VALUES ('p1', 'engineering', '2026-W51', 4, 3)")
        kept = conn.execute("SELECT promised, done FROM v_promise_kept WHERE council = 'engineering'").fetchone()
        early, before = api.post("/v1/forecasts/ratio", {"kind": "stock", "p50": 50, "p80": 80})
        for actual, first in ((12, 10), (11, 10), (9, 10), (13, 10), (10, 10)):
            conn.execute("INSERT INTO plan_ratios (kind, actual, first_forecast) VALUES ('stock', ?, ?)", (actual, first))
        scaled, after = api.post("/v1/forecasts/ratio", {"kind": "stock", "p50": 50, "p80": 80})
    assert ready["open_today"] is True and later["open_today"] is False
    assert miss == 200 and row["reason"] == "access" and row["root_cause"]
    assert bad == 422
    assert kept[0] == 4 and kept[1] == 3
    assert early == 200 and before["scaled"] is False and before["promise"] == 80
    assert scaled == 200 and after["scaled"] is True and round(after["promise"], 5) == 55
