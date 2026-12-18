"""Classify and replay through the CLI and the loopback HTTP service."""

import json
import sqlite3
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from plants import NOW, connect, plant
from orchestrator.training_http import serve

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "bin" / "training"


def _post(port: int, path: str, payload: dict) -> tuple[int, dict]:
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode())


class TrainingServiceTest(unittest.TestCase):
    def test_http_and_cli_classify_and_refuse(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            plant(conn, directory, "toolcase", text="broken tool", signature="timeout", skipped=True)
            plant(
                conn, directory, "recallcase", text="hidden memory row was not returned",
                signature="assertion failed", memory="memhidden", pass_if="memory",
            )
            conn.commit()
            db = directory / "tracker.db"
            server = serve(db)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            port = server.server_address[1]
            self.assertEqual(server.server_address[0], "127.0.0.1")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as health:
                self.assertEqual(json.loads(health.read().decode())["ok"], True)
            cli = subprocess.run(
                [sys_python(), str(BIN), "--db", str(db), "classify", "--failure", "toolcase", "--now", NOW, "--night"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(cli.returncode, 0, cli.stderr)
            self.assertEqual(json.loads(cli.stdout)["tag"], "tool")
            status, body = _post(port, "/v1/failures/recallcase/classify", {"night": True, "now": NOW})
            self.assertEqual(status, 200, body)
            self.assertEqual(body["tag"], "recall")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/root-causes/recallcase", timeout=5) as saved:
                saved_body = json.loads(saved.read().decode())
            self.assertEqual(saved_body["evidence"]["before"], "fail")
            self.assertEqual(saved_body["evidence"]["after"], "pass")
            passwd = Path("/etc/passwd").read_text()
            status, replayed = _post(port, "/v1/replays", {
                "failure_ref": "recallcase",
                "change": {"compiled_from": "owner_words"},
                "night": True,
                "now": NOW,
                "worktree": "/etc",
            })
            self.assertEqual(status, 200, replayed)
            self.assertEqual(replayed["before"], "fail")
            self.assertEqual(Path("/etc/passwd").read_text(), passwd)
            status, missing = _post(port, "/v1/failures/nosuchref/classify", {"night": True, "now": NOW})
            self.assertEqual(status, 404)
            bad = subprocess.run(
                [sys_python(), str(BIN), "--db", str(db), "serve", "--host", "0.0.0.0"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(bad.returncode, 2)
            raw_db = sqlite3.connect(db)
            with self.assertRaises(sqlite3.IntegrityError):
                raw_db.execute(
                    "INSERT INTO root_causes (id, failure_kind, failure_ref, tag, method, evidence_json, created_at)"
                    " VALUES ('bad', 'gate', 'badevidence', 'tool', 'rule', '{}', ?)",
                    (NOW,),
                )
            server.shutdown()
            conn.close()

    def test_database_refuses_a_fourth_replay_row(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            for index in range(3):
                conn.execute(
                    "INSERT INTO replays (id, failure_ref, changed, before_result, after_result, worktree, created_at)"
                    " VALUES (?, 'capdb', 'one', 'fail', 'fail', '/tmp', ?)",
                    (f"row{index}", NOW),
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO replays (id, failure_ref, changed, before_result, after_result, worktree, created_at)"
                    " VALUES ('row3', 'capdb', 'one', 'fail', 'fail', '/tmp', ?)",
                    (NOW,),
                )
            conn.close()


def sys_python() -> str:
    import sys
    return sys.executable


if __name__ == "__main__":
    unittest.main()
