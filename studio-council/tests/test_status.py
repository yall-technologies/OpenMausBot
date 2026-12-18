from orchestrator.db.ids import new_id
from tests.live_http import Running


def test_office_status_returns_milestone_proof_and_p80():
    with Running() as api:
        conn = api.httpd.app["conn"]
        milestone = "m-status"
        conn.execute(
            "INSERT INTO milestones (id, workspace, seq, title) VALUES (?, 'barn', 9, 'Stock module')",
            (milestone,),
        )
        conn.execute(
            "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, created_at) VALUES (?, ?, 1, 'pytest', 0, ?, '2026-12-18T00:00:00Z')",
            (new_id(), milestone, "proofs/stock.txt"),
        )
        conn.execute(
            "INSERT INTO forecasts (id, workspace, made_at, p50_finish, p80_finish, p90_finish, critical_path) VALUES (?, 'barn', '2026-12-18T00:00:00Z', 60, 80, 95, ?)",
            (new_id(), milestone),
        )
        status, body = api.post("/v1/status", {"role": "office", "question": "status?", "workspace": "barn"})
    assert status == 200
    assert body["milestone"] == milestone
    assert body["last_proof"] == "proofs/stock.txt"
    assert body["p80"] == 80
