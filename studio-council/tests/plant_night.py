"""One job: plant a fixture night: complaints, a case, and one untagged failure."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from plants import connect
from orchestrator.db import night_io
from orchestrator.db.improve_io import insert_case

NOW = "2026-12-18 01:00:00"
REPLY = {
    "findings": ["the gate was slow"],
    "proposals": [
        {"change": "no evidence"},
        {
            "kind": "tool", "target_path": "control/prompts/gate.txt", "diff_path": "control/diffs/night.diff",
            "case_id": "nightcase5", "evidence_ids": ["said5"], "complaint_id": "said5",
        },
        {
            "kind": "tool", "target_path": "control/prompts/gate.txt", "diff_path": "control/diffs/night.diff",
            "case_id": "nightcase1", "evidence_ids": ["said1"], "complaint_id": "said1",
        },
    ],
}


def plant(directory: Path, *, queued: bool = False) -> dict:
    studio = directory / "studio"
    (studio / "control" / "prompts").mkdir(parents=True)
    (studio / "control" / "diffs").mkdir(parents=True)
    (studio / "control" / "prompts" / "gate.txt").write_text("old prompt\n")
    (studio / "control" / "diffs" / "night.diff").write_text("--- a/control/prompts/gate.txt\n")
    (studio / "archive.json").write_text("{}\n")
    words = " ".join(f"word{index}" for index in range(7000))
    conn = connect(directory)
    conn.execute(
        "INSERT INTO complaints (id, first_message_id, words, about, times_said, last_said_at)"
        " VALUES ('said5', 'msg5', ?, 'engineering', 5, ?)",
        (words, NOW),
    )
    conn.execute(
        "INSERT INTO complaints (id, first_message_id, words, about, times_said, last_said_at)"
        " VALUES ('said1', 'msg1', 'once', 'engineering', 1, ?)",
        (NOW,),
    )
    insert_case(conn, case_id="nightcase5", born_from="said5", role="engineering", file="nightcase5.yaml", sha256="a", held_out=0, now=NOW)
    insert_case(conn, case_id="nightcase1", born_from="said1", role="engineering", file="nightcase1.yaml", sha256="b", held_out=0, now=NOW)
    extra = studio / "extra"
    extra.mkdir()
    night_io.plant_failure(conn, {
        "ref": "extratool", "text": "a second tool timed out", "signature": "timeout",
        "skipped": False, "with_check": True, "memory": False,
    }, str(extra), NOW)
    if queued:
        from orchestrator.db.insert_workspace import insert_workspace
        insert_workspace(conn, "buildws", "Build", "a build", str(studio / "build"), "branch-build", NOW)
        conn.execute("INSERT INTO milestones (id, workspace, seq, title) VALUES ('buildms', 'buildws', 1, 'build')")
        conn.execute(
            "INSERT INTO events (id, workspace, milestone, kind, state, created_at)"
            " VALUES ('build1', 'buildws', 'buildms', 'work_order', 'queued', ?)",
            (NOW,),
        )
    conn.commit()
    return {"conn": conn, "studio": studio, "db": directory / "tracker.db", "now": NOW, "reply": REPLY}


if __name__ == "__main__":
    planted = plant(Path(sys.argv[1]), queued="--queued" in sys.argv)
    planted["conn"].close()
    print(json.dumps({"db": str(planted["db"]), "studio": str(planted["studio"]), "now": planted["now"]}))
