from orchestrator.db.ids import new_id
from tests.live_http import Running


def test_queue_buffer_lanes_slip_and_alt():
    with Running() as api:
        conn = api.httpd.app["conn"]
        queued, body = api.post("/v1/plans/ready", {"tasks": [
            {"id": "t1", "blockers": [{"id": "b", "done": True}]},
            {"id": "t2", "blockers": [{"id": "c", "done": False}]},
        ]})
        half, opened = api.post("/v1/plans/buffer", {"milestone": {"used": 5, "buffer": 8, "owner_seat": "27"}})
        lanes, full = api.post("/v1/plans/lanes", {"rows": [{"seat": "27"}, {"seat": "27"}], "lanes": {"27": 1}})
        slip, briefs = api.post("/v1/plans/slip", {
            "origin": "27",
            "edges": [{"from": "27", "to": "qa-release"}, {"from": "qa-release", "to": "growth"}],
            "briefs": [
                {"council": "qa-release", "text": "Next."},
                {"council": "growth", "text": "Later."},
            ],
        })
        alt, cleared = api.post("/v1/plans/alt", {"members": ["main", "spare"], "finished": "spare"})
        woken = new_id()
        parked = new_id()
        for node, state in ((woken, "standby"), (parked, "pending")):
            conn.execute(
                "INSERT INTO plan_nodes (id, level, title, state, owner_seat, done_check, p50_min) VALUES (?, 'task', ?, ?, '27', 'pytest', 10)",
                (node, node, state),
            )
        signal = new_id()
        woke, result = api.post("/v1/plans/wake", {"signal_id": signal, "woken": woken, "parked": parked})
        states = dict(conn.execute("SELECT id, state FROM plan_nodes WHERE id IN (?, ?)", (woken, parked)).fetchall())
    assert queued == 200 and body["queue"] == ["t1"]
    assert half == 200 and opened["open_task"] is True and opened["seat"] == "27"
    assert lanes == 422 and "27" in full["error"]
    qa = next(row for row in briefs["briefs"] if row["council"] == "qa-release")
    growth = next(row for row in briefs["briefs"] if row["council"] == "growth")
    assert slip == 200 and "Slip: 27 moved." in qa["text"] and "Slip" not in growth["text"]
    assert alt == 200 and cleared["cleared"] is True and cleared["parked"] == ["main"]
    assert woke == 200 and result["messages"] == 0
    assert states[woken] == "pending" and states[parked] == "parked"
