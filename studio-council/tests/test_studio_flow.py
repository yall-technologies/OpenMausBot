import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from fake_upstream import FakeUpstream, upstream_env
from orchestrator.bot_route import council_models
from orchestrator.db.connect import connect
from orchestrator.engine_setup import council_team, install_engine
from orchestrator.hands_gate import instances
from orchestrator.intake import outcome, queue_intake
from orchestrator.studio_daemon import run_once
from orchestrator.studio_home import migrate
from orchestrator.transport import PROCESS_TIMEOUT, SEND_ID, send_id

ROOT = Path(__file__).resolve().parents[1]

STAND_IN = """#!{python}
import json, sys, urllib.request
from pathlib import Path
args = sys.argv[1:]
if args[0] == "status":
    print(json.dumps({{"ok": True}}))
    raise SystemExit(0)
bot = args[1]
text = Path(args[args.index("--message-file") + 1]).read_text()
send = args[args.index("--send-id") + 1]
with open({journal!r}, "a") as out:
    out.write(json.dumps({{"bot": bot, "text": text, "send": send}}) + "\\n")
key = Path({key!r}).read_text().strip() if Path({key!r}).is_file() else ""
body = {{"model": "council-" + bot, "messages": [{{"role": "user", "content": text}}]}}
request = urllib.request.Request({url!r} + "/v1/chat/completions", data=json.dumps(body).encode(),
                                headers={{"authorization": "Bearer " + key, "content-type": "application/json"}})
with urllib.request.urlopen(request, timeout=30) as response:
    reply = json.load(response)["choices"][0]["message"]["content"]
print(json.dumps({{"ok": True, "exitCode": 0, "threadId": "thread-" + send, "reply": {{"text": reply, "files": []}}}}))
"""


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def get(url: str):
    with urllib.request.urlopen(url, timeout=10) as response:
        return response.read().decode()


class StudioFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def script(self, name: str, text: str) -> Path:
        path = self.root / name
        path.write_text(text)
        path.chmod(0o755)
        return path

    def test_daemon_sends_each_payload_to_its_bot_and_stores_the_reply(self):
        db = self.root / "tracker.db"
        migrate(db)
        conn = connect(db)
        conn.execute("INSERT INTO events (id, kind, created_at) VALUES ('noise', 'status', '2000-01-01T00:00:00Z')")
        event_id = queue_intake(conn, "design", "Pick a layout")
        omb = self.script("omb", f"#!{sys.executable}\nimport json, sys, time\nfrom pathlib import Path\na = sys.argv[1:]\n"
                          "text = Path(a[a.index('--message-file') + 1]).read_text()\ntime.sleep(1.3)\n"
                          "print(json.dumps({'ok': True, 'threadId': 'T1', 'reply': {'text': a[1] + ':' + text}}))\n")
        self.assertEqual(run_once(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T00:00:01Z", bin_path=omb), event_id)
        result = outcome(conn, event_id)
        self.assertEqual((result["state"], result["thread_id"], result["reply"]), ("done", "T1", "design:Pick a layout"))
        lease = conn.execute("SELECT lease_until FROM events WHERE id = ?", (event_id,)).fetchone()[0]
        self.assertGreater(lease, "2026-12-18T00:00:01Z")
        self.assertEqual(conn.execute("SELECT state FROM events WHERE id = 'noise'").fetchone()[0], "queued")
        self.assertGreaterEqual(PROCESS_TIMEOUT, 45 * 60)
        for raw in ("e1", "replan-2026-12-18 00:00:00", "x" * 200):
            self.assertRegex(send_id(raw), SEND_ID)
        conn.close()

    def test_engine_config_matches_mausbot(self):
        found = instances()
        for entry in found.values():
            self.assertLessEqual(set(entry), {"driver", "displayName", "environment", "enabled", "hidden", "access", "config"})
        config = found["studio-council"]["config"]
        self.assertEqual(config["url"], "http://127.0.0.1:8010/v1")
        self.assertEqual(config["managedModels"], council_models())
        self.assertFalse(found["studio-hands"]["enabled"])
        target = self.root / "config.json"
        target.write_text(json.dumps({"instances": {"claude": {"driver": "claudeAgent"}}, "other": 1}))
        backup = install_engine(target, "k" * 20, 8010, ROOT.parent)
        body = json.loads(target.read_text())
        self.assertEqual(set(body["instances"]), {"claude", "studio-council"})
        self.assertEqual(body["instances"]["studio-council"]["environment"]["STUDIO_PROXY_KEY"], "k" * 20)
        self.assertEqual(body["other"], 1)
        self.assertTrue(backup.is_file())
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        team = council_team((ROOT / "control" / "studio-team.yaml").read_text())
        self.assertNotIn("eng-exec", team)
        self.assertEqual(team.count("model: studio-council/"), 13)

    def test_start_runs_intake_through_the_proxy(self):
        upstream = FakeUpstream()
        home = self.root / "home"
        proxy_port, mission_port = free_port(), free_port()
        journal = self.root / "journal.jsonl"
        omb = self.script("omb", STAND_IN.format(python=sys.executable, journal=str(journal), key=str(home / "proxy.key"),
                                                 url=f"http://127.0.0.1:{proxy_port}"))
        env = {key: value for key, value in os.environ.items() if not key.startswith(("OLLAMA_", "STUDIO_"))}
        env.update(upstream_env(upstream.url))
        base = [sys.executable, str(ROOT / "bin" / "studio"), "--home", str(home), "--omb", str(omb),
                "--proxy-port", str(proxy_port), "--mission-port", str(mission_port)]
        process = subprocess.Popen([*base, "start"], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            lines = [process.stdout.readline() for _ in range(5)]
            self.assertEqual([line.strip() for line in lines[:4]], ["proxy: healthy", "daemon: healthy", "mission: healthy", "mausbot: healthy"])
            asked = subprocess.run([*base, "ask", "product", "What ships first?", "--wait", "30"], env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(asked.returncode, 0, asked.stdout + asked.stderr)
            result = json.loads(asked.stdout)
            self.assertIn("Council answer to: What ships first?", result["reply"])
            sent = json.loads(journal.read_text().splitlines()[0])
            self.assertEqual((sent["bot"], sent["text"], sent["send"]), ("product", "What ships first?", result["event"]))
            mission = f"http://127.0.0.1:{mission_port}"
            state = json.loads(get(mission + "/api/state"))
            self.assertEqual(state["counts"], {"done": 1})
            self.assertEqual(state["turns"][0]["council"], "product")
            self.assertIn("Council answer to: What ships first?", get(mission + "/"))
            self.assertIn("Stage 4", get(mission + "/turn/" + state["turns"][0]["id"]))
            cross = urllib.request.Request(mission + "/pause", data=b'{"paused": true}', headers={"origin": "http://evil.example"})
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(cross, timeout=5)
            self.assertEqual(caught.exception.code, 403)
        finally:
            process.send_signal(signal.SIGTERM)
            process.wait(timeout=20)
            process.stdout.close()
            upstream.close()
        self.assertEqual(process.returncode, 0)
        time.sleep(0.1)
        with self.assertRaises(OSError):
            get(f"http://127.0.0.1:{proxy_port}/health")


if __name__ == "__main__":
    unittest.main()
