"""R-17: unmeasured failures, the model-change lock, and distilled wins."""

import json
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from plants import NOW, connect, plant
from phoenix_stub import Phoenix
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.fix_http import bind_root
from orchestrator.improve import ProposalRefused, distill_win, propose
from orchestrator.root_cause import classify
from orchestrator.training_http import serve

ROOT = Path(__file__).resolve().parents[1]
CASE = """description: steplock
vars:
  input: '{"task": "ship the gate"}'
assert:
  - type: contains-json
    value: task
"""


def _post(port: int, path: str, payload: dict) -> tuple[int, dict]:
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode())


class R17Test(unittest.TestCase):
    def test_unmeasured_model_lock_removal_and_a_large_win(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            plant(conn, directory, "nocheck1", text="item with no check", signature="assertion failed", with_check=False)
            result = classify(conn, "nocheck1", night=True, now=NOW)
            self.assertEqual(result["tag"], "unmeasured")
            plant(conn, directory, "toolcase", text="broken tool", signature="timeout")
            classify(conn, "toolcase", night=True, now=NOW)
            cause = conn.execute("SELECT id FROM root_causes WHERE failure_ref = 'toolcase'").fetchone()["id"]
            studio = directory / "studio"
            (studio / "control" / "prompts").mkdir(parents=True)
            (studio / "control" / "prompts" / "gate.txt").write_text("old\n")
            (studio / "control" / "protected_paths.json").write_text((ROOT / "control" / "protected_paths.json").read_text())
            conn.commit()
            phoenix = Phoenix()
            server = serve(directory / "tracker.db")
            bind_root(server, studio)
            thread_port = server.server_address[1]
            import threading
            threading.Thread(target=server.serve_forever, daemon=True).start()
            status, body = _post(thread_port, "/v1/improvements", {
                "kind": "model_route", "target_path": "control/prompts/gate.txt", "new_text": "run the named checks\n",
                "case_text": CASE, "case_id": "steplock", "proposer": "engineering", "source": "root_causes",
                "root_cause_id": cause, "now": NOW, "phoenix_url": phoenix.url,
            })
            self.assertEqual(status, 409, body)
            self.assertIn("model_route", body["error"])
            status, body = _post(thread_port, "/v1/improvements", {
                "kind": "process", "target_path": "control/prompts/gate.txt", "new_text": "run the named checks\n",
                "case_text": CASE, "case_id": "steplock", "proposer": "engineering", "source": "night",
                "adds_step": 1, "now": NOW, "phoenix_url": phoenix.url,
            })
            self.assertEqual(status, 409, body)
            self.assertIn("removal_considered", body["error"])
            insert_workspace(conn, "sized", "Sized", "items", str(directory / "sized"), "branch-sized", NOW)
            for milestone, title, exit_code in (
                ("largewin", "L hard item", 0), ("smallwin", "S easy item", 0), ("retrywin", "L failed first", 1),
            ):
                conn.execute(
                    "INSERT INTO milestones (id, workspace, seq, title) VALUES (?, 'sized', ?, ?)",
                    (milestone, 1 if milestone == "largewin" else 2 if milestone == "smallwin" else 3, title),
                )
                conn.execute(
                    "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, created_at)"
                    " VALUES (?, ?, 1, 'check', ?, 'out', ?)",
                    (milestone + "g", milestone, exit_code, NOW),
                )
            self.assertIsNotNone(distill_win(conn, "largewin", now=NOW))
            self.assertIsNone(distill_win(conn, "smallwin", now=NOW))
            self.assertIsNone(distill_win(conn, "retrywin", now=NOW))
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM procedures").fetchone()[0], 1)
            with self.assertRaises(ProposalRefused) as caught:
                propose(
                    conn, root=studio, now=NOW, phoenix_url=phoenix.url, kind="process",
                    target_path="control/prompts/gate.txt", new_text="x\n", case_text=CASE, case_id="park1",
                    proposer="engineering", source="night", adds_step=1, removal_considered="looked at later steps",
                )
            self.assertIn("already passes", str(caught.exception))
            server.shutdown()
            phoenix.close()
            conn.close()


if __name__ == "__main__":
    unittest.main()
