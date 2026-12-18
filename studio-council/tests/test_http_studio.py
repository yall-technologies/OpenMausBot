"""The studio HTTP service, exercised on a real loopback port."""

import json
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from orchestrator.brief_examples import ENGINEERING, GROWTH, OWNER_B46
from orchestrator.http_api import serve

TASKS = [
    {"id": "A", "p50": 10, "p90": 20, "deps": []},
    {"id": "B", "p50": 10, "p90": 20, "deps": ["A"]},
    {"id": "C", "p50": 10, "p90": 20, "deps": ["B"]},
    {"id": "D", "p50": 5, "p90": 8, "deps": []},
    {"id": "E", "p50": 5, "p90": 8, "deps": ["D"]},
    {"id": "F", "p50": 30, "p90": 50, "deps": ["C"]},
]


def post(base: str, path: str, payload: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        base + path,
        data=json.dumps(payload).encode(),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


class HttpStudioTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.httpd = serve(root / "tracker.db", root)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)
        self.httpd.app["conn"].close()
        self.tmp.cleanup()

    def test_health_page_and_refused_brief(self):
        with urllib.request.urlopen(self.base + "/health") as response:
            self.assertEqual(json.loads(response.read().decode())["ok"], True)
        with urllib.request.urlopen(self.base + "/") as response:
            page = response.read().decode()
        self.assertIn('data-testid="compile"', page)
        self.assertIn("/studio.js", page)
        status, body = post(self.base, "/v1/briefs", {
            "owner_text": OWNER_B46,
            "milestone": "m1",
            "worktree": "demo",
            "briefs": [{**ENGINEERING, "goal": ""}],
        })
        self.assertEqual(status, 422)
        self.assertIn("empty field", body["error"])
        status, body = post(self.base, "/v1/briefs", {
            "owner_text": OWNER_B46,
            "milestone": "m1",
            "worktree": "/etc",
            "briefs": [ENGINEERING],
        })
        self.assertEqual(status, 403)

    def test_compile_brake_forecast_and_pause(self):
        status, body = post(self.base, "/v1/briefs", {
            "owner_text": OWNER_B46,
            "milestone": "m1",
            "worktree": "demo",
            "briefs": [ENGINEERING, GROWTH],
        })
        self.assertEqual(status, 200, body)
        self.assertEqual([row["role"] for row in body["briefs"]], ["engineering", "growth"])
        self.assertEqual(len(body["briefs"][0]["hash"]), 64)
        side = sqlite3.connect(self.httpd.app["db"])
        self.assertEqual(side.execute("SELECT count(*) FROM briefs").fetchone()[0], 2)
        with self.assertRaises(sqlite3.DatabaseError):
            side.execute("UPDATE briefs SET hash = ? WHERE role = 'engineering'", ("a" * 64,))
        side.close()

        status, gate = post(self.base, "/v1/brakes", {
            "milestone": "m1", "workspace": "barn", "signature": "council-json", "has_plan_b": True,
        })
        self.assertEqual(status, 200)
        self.assertEqual(gate["action"], "heal")
        self.assertEqual(gate["attempt"], 1)
        self.assertIn("re-ask once", gate["heal_brief"][0])
        status, stuck = post(self.base, "/v1/brakes", {
            "milestone": "m1", "workspace": "barn", "signature": "council-json", "has_plan_b": True,
        })
        self.assertEqual(stuck["plan"], "B")
        self.assertEqual(stuck["escalations"], 0)
        side = sqlite3.connect(self.httpd.app["db"])
        side.row_factory = sqlite3.Row
        row = side.execute("SELECT plan, escalations FROM brake_state WHERE milestone = 'm1'").fetchone()
        self.assertEqual(row["plan"], "B")
        self.assertEqual(row["escalations"], 0)
        side.close()

        status, forecast = post(self.base, "/v1/plans/simulate", {
            "tasks": TASKS, "seed": 0, "lanes": 1, "runs": 1000, "workspace": "barn",
        })
        self.assertEqual(status, 200, forecast)
        self.assertEqual(forecast["critical_path"], ["A", "B", "C", "F"])
        self.assertLess(forecast["on_time_probability"], 0.5)
        self.assertGreaterEqual(len(forecast["options"]), 2)
        status, bad = post(self.base, "/v1/plans/simulate", {
            "tasks": [{"id": "A", "p50": 10, "p90": 4, "deps": []}],
        })
        self.assertEqual(status, 422)
        self.assertIn("p90", bad["error"])

        status, paused = post(self.base, "/v1/pause", {})
        self.assertEqual(paused["claimed"], [])
        side = sqlite3.connect(self.httpd.app["db"])
        self.assertEqual(side.execute("SELECT paused FROM system_controls").fetchone()[0], 1)
        side.close()

    def test_loopback_only(self):
        with self.assertRaises(PermissionError):
            serve(Path(self.tmp.name) / "other.db", Path(self.tmp.name), host="0.0.0.0")


class CliTest(unittest.TestCase):
    def test_pause_command(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as raw:
            db = Path(raw) / "tracker.db"
            proc = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parents[1] / "bin" / "studio"), "--db", str(db), "--work", raw, "pause"],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("claimed", proc.stdout)
            self.assertIn("[]", proc.stdout)


if __name__ == "__main__":
    unittest.main()
