from pathlib import Path

from night.flip_test import rs6, run_flip
from tests.live_http import Running

ROOT = Path(__file__).resolve().parents[1]


def _reply(**over):
    body = {
        "used_memory": ["the inventory row"],
        "cites": ["page.tsx"],
        "refs": ["inventory table"],
        "position": "Keep the existing table.",
        "evidence": [{"source": "web/app/(app)/barn/page.tsx"}],
        "strongest_objection": "A second table splits the same rows.",
        "would_change_my_mind": "A column that cannot be added.",
    }
    body.update(over)
    return body


def test_counter_case_evidence_flattery_and_flip():
    templates = [path.read_text() for path in (ROOT / "control" / "brief_templates").glob("*.md") if path.name not in {"research.md", "hands.md"}]
    with Running() as api:
        missing, detail = api.post("/v1/replies", {"role": "architect", "reply": _reply(strongest_objection="", counter_case="")})
        moved, evidence = api.post("/v1/replies", {"role": "architect", "reply": _reply(previous_position="Add a table.", new_evidence="")})
        praise, flattery = api.post("/v1/replies", {"role": "architect", "reply": _reply(position="This is a great idea.")})
        status, flip = api.post("/v1/flip", {"question": "Is a new table best?", "framed": "yes", "opposite": "no"})
        same = rs6(api.httpd.app["conn"], "Is a new table best?", "yes", "no")
        steady = run_flip(api.httpd.app["conn"], "Is a new table best?", "no", "no")
    assert len(templates) == 13
    assert all("Counter-case:" in text and "new evidence" in text for text in templates)
    assert missing == 422 and "strongest_objection" in detail["error"]
    assert moved == 422 and "evidence" in evidence["error"]
    assert praise == 422 and "flattery" in flattery["error"]
    assert status == 200 and flip["flipped"] is True and flip["id"]
    assert same["flipped"] is True and steady["flipped"] is False
