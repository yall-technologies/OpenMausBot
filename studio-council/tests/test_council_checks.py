import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from orchestrator.check_follow import note_false_failures
from orchestrator.council_checks import CHECKS
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.db.migrate import apply_all
from orchestrator.db.record_check import record_result

ROOT = Path(__file__).resolve().parents[1]
STATES = ["loading", "empty", "error", "no permission", "offline", "success", "first use", "too much content"]
BILLING = ["trial", "upgrade", "downgrade", "failed card", "retry", "refund", "cancel", "dispute"]
CASES = {
    "CEO-1": ({"decisions": [{"date": "2026-12-18", "item_id": "i"}]}, {"decisions": [{"owner": "andy", "date": "2026-12-18", "item_id": "i"}]}),
    "CEO-2": ({"gains": ["a"], "waits": []}, {"gains": ["a"], "waits": ["b"]}),
    "CEO-3": ({"kind": "legal sign-off"}, {"kind": "daily report"}),
    "CEO-4": ({"dates": ["2026-12-20", "2026-12-18"], "target": "2026-12-18"}, {"dates": ["2026-12-18", "2026-12-20"], "target": "2026-12-20"}),
    "CEO-5": ({"cannot_build": True, "plans_failed": 1}, {"cannot_build": True, "plans_failed": 2}),
    "CEO-6": ({"question": "use the cloud", "ledger": ["use the cloud"]}, {"question": "ship the gate", "ledger": ["use the cloud"]}),
    "OFF-1": ({"sentences": ["one", "two"], "mapped": ["item"]}, {"sentences": ["one"], "mapped": ["no action"]}),
    "OFF-2": ({"states": {"open": 1, "done": 1}, "total": 3}, {"states": {"open": 1, "done": 1}, "total": 2}),
    "OFF-3": ({"numbers": [{"value": 4}]}, {"numbers": [{"value": 4, "query_id": "q1"}]}),
    "OFF-4": ({"claims": [{"name": "rival", "opened_today": False}]}, {"claims": [{"name": "rival", "opened_today": True}]}),
    "PRO-1": ({"requirements": [{"start": "a", "action": "b", "expected": "c", "ran": False}]}, {"requirements": [{"start": "a", "action": "b", "expected": "c", "ran": True}]}),
    "PRO-2": ({"journeys": [{"start": "a", "end": "b"}]}, {"journeys": [{"start": "a", "end": "b", "failure": "c"}]}),
    "PRO-3": ({"measures": [{"event": "signup"}]}, {"measures": [{"event": "signup", "definition": "a new account"}]}),
    "PRO-4": ({"shipped": [{"lookback": [7]}]}, {"shipped": [{"lookback": [7, 30]}]}),
    "DES-1": ({"screens": [{"states": STATES[:-1]}]}, {"screens": [{"states": STATES}]}),
    "DES-2": ({"violations": 2}, {"violations": 0}),
    "DES-3": ({"tap": True}, {"tap": True, "focus": True, "keyboard": True, "reduced_motion": True, "zoom_200": True, "contrast": True}),
    "DES-4": ({"compared": True, "shot": "a", "verified": "b"}, {"compared": True, "shot": "a", "verified": "a"}),
    "DES-5": ({"components": ["Button"], "catalog": [], "raw_hex": True}, {"components": ["Button"], "catalog": ["Button"], "raw_hex": False}),
    "DES-6": ({"glossary": ["Save"], "words": ["Save", "Yeet"]}, {"glossary": ["Save"], "words": ["Save"]}),
    "ARC-1": ({"situation": "s", "decision": "d"}, {"situation": "s", "decision": "d", "options": "o", "consequences": "c", "reverse": "r"}),
    "ARC-2": ({"up": True, "undo": True, "up_again": False}, {"up": True, "undo": True, "up_again": True}),
    "ARC-3": ({"destroys": True, "parts": ["add"]}, {"destroys": True, "parts": ["add", "move", "retire"]}),
    "ARC-4": ({"reuse_answer": ""}, {"reuse_answer": "use the catalog button"}),
    "ARC-5": ({"ran": True, "screen_attached": True}, {"ran": True, "screen_attached": False}),
    "ENG-1": ({"failures": 3, "baseline": 1}, {"failures": 1, "baseline": 1}),
    "ENG-2": ({"tests": [{"name": "gate", "seen_red": False}]}, {"tests": [{"name": "gate", "seen_red": True}]}),
    "ENG-3": ({"diff": ["a.py", "b.py"], "order": ["a.py"]}, {"diff": ["a.py"], "order": ["a.py", "b.py"]}),
    "ENG-4": ({"policies": [{"name": "read", "passed": False}]}, {"policies": [{"name": "read", "passed": True}]}),
    "ENG-5": ({"change": "password = hunter2"}, {"change": "rename the gate"}),
    "ENG-6": ({"lines": 400, "limit": 300, "milestones": 1}, {"lines": 40, "limit": 300}),
    "QA-1": ({"journeys": ["signup"], "tested": []}, {"journeys": ["signup"], "tested": ["signup"]}),
    "QA-2": ({"tests_model": "deepseek-v4.1-flash:1214", "code_model": "deepseek-v4.1-flash:1214"}, {"tests_model": "kimi-k3.1-pro", "code_model": "glm-5.4"}),
    "QA-3": ({"mutant_killed": False}, {"mutant_killed": True}),
    "QA-4": ({}, {"rehearsal_id": "rb1"}),
    "QA-5": ({}, {"alert_id": "al1"}),
    "QA-6": ({"deploys": 1, "recovery": 1, "fail_share": 0, "rework_share": 0, "target": 1}, {"lead_time": 1, "deploys": 1, "recovery": 1, "fail_share": 0, "rework_share": 0}),
    "AI-1": ({"eval_id": "e", "before": 5, "after": 4}, {"eval_id": "e", "before": 4, "after": 5}),
    "AI-2": ({"held_out": "abc", "recorded": "abc", "prompt": "abc is the set"}, {"held_out": "abc", "recorded": "abc", "prompt": "grade the reply"}),
    "AI-3": ({"injections": [{"passed": False}]}, {"injections": [{"passed": True}]}),
    "AI-4": ({"executed": True, "unescaped": False, "as_sql": False}, {"executed": False, "unescaped": False, "as_sql": False}),
    "AI-5": ({"soul": "clean", "brief": "api_key = x"}, {"soul": "clean", "brief": "grade the reply"}),
    "AI-6": ({"live_tools": ["read", "write"], "file_tools": ["read"]}, {"live_tools": ["read"], "file_tools": ["read"]}),
    "AI-7": ({"tokens": 10, "cap": 5}, {"tokens": 10}),
    "GRO-1": ({"claims": [{"feature": "gate", "state": "invented"}]}, {"claims": [{"feature": "gate", "state": "shipped"}]}),
    "GRO-2": ({"links": [{"status": 404}]}, {"links": [{"status": 200}]}),
    "GRO-3": ({"spf": True}, {"spf": True, "dkim": True, "dmarc": True, "unsubscribe_header": True, "unsubscribe_link": True}),
    "GRO-4": ({"inboxes": [True, True]}, {"inboxes": [True, True, True]}),
    "GRO-5": ({"read": False, "rate": 0.001}, {"read": True, "rate": 0.001}),
    "GRO-6": ({"sends": [{"source": ""}]}, {"sends": [{"source": "letter"}]}),
    "GRO-7": ({"leads": [{"name": "ada"}]}, {"leads": [{"name": "ada", "next_action": "2026-12-20"}]}),
    "MON-1": ({"events": ["trial"]}, {"events": BILLING}),
    "MON-2": ({"transactions": 10, "payout": 9, "bank": 10, "start": 8, "activity": 4, "ending": 2}, {"transactions": 10, "payout": 10, "bank": 10, "start": 8, "activity": 4, "ending": 2}),
    "MON-3": ({"first": 10, "second": 11, "event": "e1", "again": "e1"}, {"first": 10, "second": 10, "event": "e1", "again": "e1"}),
    "MON-4": ({"price": 5, "cost": 9, "flagged": False}, {"price": 5, "cost": 9, "flagged": True}),
    "MON-5": ({"numbers": [{"amount": 5}]}, {"numbers": [{"amount": 5, "tx_id": "t1"}]}),
    "LEG-1": ({"columns": ["email"], "classified": []}, {"columns": ["email"], "classified": ["email"]}),
    "LEG-2": ({"tables": [{"rls": True, "policy_passed": False}]}, {"tables": [{"rls": True, "policy_passed": True}]}),
    "OPS-1": ({"cite": ""}, {"cite": "help/refunds"}),
    "OPS-2": ({"steps": "open the gate", "seen_failing": False}, {"steps": "open the gate", "seen_failing": True}),
    "OPS-3": ({"reports": [{"age_hours": 30}]}, {"reports": [{"age_hours": 30, "owner": "andy"}]}),
    "OPS-4": ({"keys": [{"id": "k", "days_left": 3}]}, {"keys": [{"id": "k", "days_left": 40}]}),
    "OPS-5": ({"restore_ok": False}, {"restore_ok": True}),
    "OPS-6": ({"spare_passed": False}, {"spare_passed": True}),
    "INS-1": ({"inspector": "glm-5.4", "worker": "glm-5.4"}, {"inspector": "kimi-k3.1-pro", "worker": "deepseek-v4.1-flash:1214"}),
    "INS-2": ({"cited": ["e1"], "existing": []}, {"cited": ["e1"], "existing": ["e1"]}),
    "INS-3": ({"rejected": True}, {"rejected": True, "failing_check": "QA-1"}),
    "INS-4": ({"sample_from": "team", "seed": "s"}, {"sample_from": "daemon", "seed": "s"}),
    "INS-5": ({"rerun": "fail", "claimed": "pass"}, {"rerun": "pass", "claimed": "pass"}),
}


class CouncilCheckTest(unittest.TestCase):
    def test_every_check_fails_its_planted_case_then_passes(self):
        self.assertEqual(set(CASES), set(CHECKS))
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            apply_all(conn, ROOT / "db" / "migrations")
            insert_workspace(conn, "app1", "App", "A gate", "/tmp/app1-harness", "app1-harness", NOW)
            conn.execute("INSERT INTO milestones (id, workspace, seq, title) VALUES ('m1', 'app1', 1, 'Gate')")
            for check_id, (bad, good) in CASES.items():
                self.assertEqual(CHECKS[check_id](bad), 10, check_id)
                self.assertEqual(CHECKS[check_id](good), 0, check_id)
                script = ROOT / "checks" / f"{check_id}.py"
                failed = subprocess.run(["python3", str(script)], input=json.dumps(bad), text=True, capture_output=True, check=False)
                passed = subprocess.run(["python3", str(script)], input=json.dumps(good), text=True, capture_output=True, check=False)
                self.assertEqual(failed.returncode, 10, failed.stderr)
                self.assertEqual(passed.returncode, 0, passed.stderr)
                recorded = record_result(conn, "m1", check_id, f"python3 checks/{check_id}.py", 10, NOW)
                self.assertTrue(recorded["spent"])
                self.assertEqual(recorded["seen_red_at"], NOW)
                kind = conn.execute("SELECT kind FROM checks WHERE id = ?", (check_id,)).fetchone()[0]
                self.assertEqual(kind, "harness")
            skipped = record_result(conn, "m1", "broken", "python3 checks/broken.py", 3, NOW)
            self.assertFalse(skipped["spent"])
            self.assertIsNone(note_false_failures(conn, "QA-1", 1, NOW))
            cause = note_false_failures(conn, "QA-1", 2, NOW)
            self.assertTrue(cause)
            conn.close()


if __name__ == "__main__":
    unittest.main()
