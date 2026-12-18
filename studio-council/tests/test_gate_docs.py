from orchestrator.gate_docs import schema_accepts
from tests.live_http import Running


def test_a_missing_document_is_sent_back_to_its_owner():
    with Running() as api:
        status, body = api.post("/v1/gate-docs", {"kind": "any", "present": ["ai_boundary", "threat_model", "data_map", "alternatives", "unit_cost", "launch"]})
        missing, detail = api.post("/v1/gate-docs", {"kind": "charges", "present": ["ai_boundary", "threat_model", "data_map", "alternatives", "unit_cost", "launch"]})
    assert status == 200 and body["ok"] is True
    assert missing == 422 and detail["error"] == "sent back to money: billing"
    assert schema_accepts("ai_boundary", {"decides": "reorder", "suggests": "copy", "never_touch": "production"})
    assert schema_accepts("threat_model", {"asset": "stock", "threat": "leak", "mitigation": "membership"})
    assert schema_accepts("data_map", {"store": "inventory", "fields": "count", "who_reads": "member"})
    assert schema_accepts("alternatives", {"alternatives": ["reuse", "column", "new table"]})
    assert not schema_accepts("alternatives", {"alternatives": ["reuse"]})
    assert schema_accepts("billing", {"lifecycle": "charge", "chargeback_test": "one refund"})
    assert schema_accepts("unit_cost", {"full_use_cost": "1", "unit": "message"})
    assert schema_accepts("launch", {"audience": "barns", "date": "2026-12-18", "check": "one signup"})
