import json
from pathlib import Path

from orchestrator.specialists import load
from tests.live_http import Running

ROOT = Path(__file__).resolve().parents[1]
COUNCILS = {"ceo","office","product","design","architect","engineering","qa-release","ai-council","growth","money","legal-safety","ops-support","inspector"}


def test_match_coverage_and_stage():
    rows = load()
    originals = [row for row in rows if row["id"].startswith("S-")]
    assert len(originals) == 92
    assert {row["council"] for row in originals} <= COUNCILS
    assert all(row["council"] in COUNCILS for row in originals)
    with Running() as api:
        pay, payments = api.post("/v1/specialists/match", {"text": "Take payments for the barn", "stage": 1})
        blocked, detail = api.post("/v1/specialists/match", {"text": "Take payments", "stage": 1, "verdicts": {}})
        early, hidden = api.post("/v1/specialists/match", {"text": "Issue a refund", "stage": 1})
        late, shown = api.post("/v1/specialists/match", {"text": "Issue a refund", "stage": 3})
        demo, growth = api.post("/v1/specialists/match", {"text": "Book a demo", "stage": 3})
        proposed, body = api.post("/v1/specialists/proposal", {"playbooks": [
            {"blames": "payments"}, {"blames": "payments"}, {"blames": "payments"},
        ]})
        failed, archived = api.post("/v1/specialists/fail", {"id": "N-24", "uses": 3})
        shrunk, gate = api.post("/v1/specialists/shrink", {"before": [{"id": "S-01"}], "after": []})
    assert pay == 200 and any(row["council"] == "money" for row in rows if row["id"] in payments["ids"])
    assert blocked == 422 and "blocks push" in detail["error"]
    assert early == 200 and "N-24" not in hidden["ids"]
    assert late == 200 and "N-24" in shown["ids"]
    n20 = next(row for row in rows if row["id"] == "N-20")
    assert demo == 200 and "N-20" in growth["ids"] and n20["council"] == "growth" and "money" in n20["ripple"]
    assert proposed == 200 and body["proposals"] == 1 and "exits 0" in body["test"]
    assert failed == 200 and archived["row"]["status"] == "archived" and archived["archive"]["record"]["id"] == "N-24"
    assert shrunk == 200 and gate["shrinks"] is True
    live = [row for row in rows if row["id"].startswith("N-") and row["status"] == "live" and row["stage"] == 1]
    armed = [row for row in rows if row["id"].startswith("N-") and row["status"] == "armed"]
    later = [row for row in rows if row["id"].startswith("N-") and row["status"] == "later"]
    assert len(rows) == 119 and {row["id"] for row in live} == {"N-01", "N-02", "N-03", "N-04", "N-07", "N-10", "N-15", "N-18"}
    assert len(armed) == 3 and len(later) == 16
    assert next(row for row in rows if row["id"] == "N-19")["lead_seat"] == 45
    assert next(row for row in rows if row["id"] == "N-17")["council"] == "money"
    loops = json.loads((ROOT / "control" / "loops.json").read_text())
    assert len(loops) == 9 and all(row["status"] == "live" for row in loops)
    wheel = json.loads((ROOT / "control" / "wheel.json").read_text())
    placed = [name for names in wheel["quarters"].values() for name in names]
    placed += wheel["centre"] + wheel["outside"]
    assert placed.count("ceo") == 1 and "inspector" in wheel["outside"] and "growth" == wheel["seat_45"]
    assert all(label["verified"] is False for label in wheel["ring_labels"])
    assert "Placement is the table" in (ROOT / "control" / "wheel_reading.md").read_text()
    archive = json.loads((ROOT / "control" / "archive.json").read_text())
    assert archive and all(row["source"] for row in archive)
