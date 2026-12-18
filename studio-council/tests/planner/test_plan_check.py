import json
from pathlib import Path

from tests.live_http import Running


def _node(name, **over):
    row = {"id": name, "owner": "engineering", "level": "task", "done_check": "pytest", "scenarios": ["one"]}
    row.update(over)
    return row


def test_cycle_owner_capacity_and_rolling_window():
    with Running() as api:
        cycle, detail = api.post("/v1/plans/check", {"plan": {"nodes": [_node("a"), _node("b")], "edges": [
            {"from": "a", "to": "b", "kind": "needs"},
            {"from": "b", "to": "a", "kind": "needs"},
        ]}})
        ripple, ok = api.post("/v1/plans/check", {"plan": {"nodes": [_node("a"), _node("b")], "edges": [
            {"from": "a", "to": "b", "kind": "ripple"},
            {"from": "b", "to": "a", "kind": "ripple"},
        ]}})
        unowned, owner = api.post("/v1/plans/check", {"plan": {"nodes": [_node("a", owner="")], "edges": []}})
        blank, check = api.post("/v1/plans/check", {"plan": {"nodes": [_node("a", done_check="")], "edges": []}})
        late, date = api.post("/v1/plans/check", {"plan": {"nodes": [_node("a")], "edges": [], "finish_day": 40, "capacity_day": 10}})
        slow, named = api.post("/v1/plans/check", {"plan": {"nodes": [_node("a", slow=True, critical=True)], "edges": []}})
        scenario, missing = api.post("/v1/plans/check", {"plan": {"nodes": [_node("crit", critical=True, scenarios=[])], "edges": []}})
        rolled, window = api.post("/v1/plans/rolling", {"milestones": [
            {"id": "near", "days_out": 10, "tasks": [{"id": "t1"}]},
            {"id": "far", "days_out": 21, "tasks": [{"id": "t2"}]},
        ]})
    assert cycle == 422 and detail["error"].startswith("cycle")
    assert ripple == 200 and ok["ok"] is True
    assert unowned == 422 and owner["error"].startswith("unowned")
    assert blank == 422 and "done_check" in check["error"]
    assert late == 422 and date["error"] == "date past capacity"
    assert slow == 422 and named["error"].startswith("slow")
    assert scenario == 422 and missing["error"].startswith("scenario")
    far = next(row for row in window["milestones"] if row["id"] == "far")
    near = next(row for row in window["milestones"] if row["id"] == "near")
    assert rolled == 200 and far["tasks"] == [] and near["tasks"]
    race = json.loads((Path(__file__).resolve().parents[2] / "control" / "race.json").read_text())
    assert race["day0"] == "2026-12-18" and race["counts_from"] == "day0"
