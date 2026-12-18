from tests.live_http import Running


def test_a_trigger_shadows_five_tasks_and_schedules_the_recheck():
    tasks = [{"id": f"t{i}"} for i in range(5)]
    with Running() as api:
        status, body = api.post("/v1/org", {"trigger": "repeat-blame", "tasks": tasks, "mini_apps": 1, "old": {"shape": "one council"}})
        refused, detail = api.post("/v1/org", {"trigger": "new-agent", "tasks": tasks, "mini_apps": 4, "old": {}})
        row = api.httpd.app["conn"].execute("SELECT recheck_at, report_line, shadow_json FROM org_changes WHERE id = ?", (body["id"],)).fetchone()
    assert status == 200 and len(body["shadow"]) == 5 and body["archive"]["shape"] == "one council"
    assert row["report_line"] == body["report"] and row["recheck_at"] == body["recheck_at"]
    assert refused == 422 and "5 mini apps" in detail["error"]
