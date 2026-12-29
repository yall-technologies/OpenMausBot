import json
import sqlite3
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

from orchestrator.db.connect import connect
from orchestrator.states import claim, reclaim
from orchestrator.studio_daemon import main, run_once, serve
from orchestrator.transport import read_events, send, send_id

CORE = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0001_studio_core.sql"
RUN = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0014_run_side.sql"
SENDS = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019a_omb_sends.sql"


def base() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(CORE.read_text())
    conn.executescript(RUN.read_text())
    conn.executescript(SENDS.read_text())
    conn.execute("INSERT INTO events (id, kind, created_at) VALUES ('e1', 'plan', '2026-12-18T00:00:00Z')")
    return conn


def _files(root: Path):
    omb = root / "omb"
    omb.write_text("#!/bin/sh\nexit 0\n")
    omb.chmod(0o755)
    message = root / "message.txt"
    message.write_text("hello\n")
    return omb, message


def _ok(thread):
    def runner(argv, timeout):
        return subprocess.CompletedProcess(argv, 0, json.dumps({"thread_id": thread}), "")
    return runner


class DaemonTest(unittest.TestCase):
    def test_claim_once_and_restart_does_not_double(self):
        conn = base()
        calls = []

        def runner(argv, timeout):
            calls.append(argv)
            self.assertIn("--send-id", argv)
            self.assertIn("--timeout", argv)
            self.assertIn("45m", argv)
            self.assertIn(send_id("e1"), argv)
            self.assertIn("run", argv)
            return subprocess.CompletedProcess(argv, 0, json.dumps({"thread_id": "thread-1"}), "")

        with tempfile.TemporaryDirectory() as raw:
            omb, message = _files(Path(raw))
            kwargs = {"bin_path": omb, "message_file": message, "runner": runner}
            self.assertEqual(run_once(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T01:00:00Z", **kwargs), "e1")
            self.assertIsNone(claim(conn, "daemon", "2026-12-18T00:01:00Z", "2026-12-18T01:00:00Z"))
            self.assertIsNone(run_once(conn, "daemon", "2026-12-18T00:02:00Z", "2026-12-18T01:00:00Z", **kwargs), )
            self.assertEqual(len(calls), 1)
            self.assertEqual(conn.execute("SELECT thread_id, state FROM events").fetchone(), ("thread-1", "done"))

    def test_a_stored_send_id_does_not_start_a_second_process(self):
        conn = base()
        calls = []

        def runner(argv, timeout):
            calls.append(argv)
            return subprocess.CompletedProcess(argv, 0, json.dumps({"thread_id": "thread-1"}), "")

        with tempfile.TemporaryDirectory() as raw:
            omb, message = _files(Path(raw))
            event = {"id": "e1", "kind": "plan", "thread_id": None}
            self.assertEqual(send(conn, event, bin_path=omb, message_file=message, bot="ceo", timeout=5, finished_at="2026-12-18T00:00:00Z", runner=runner), "thread-1")
            event["thread_id"] = None
            self.assertEqual(send(conn, event, bin_path=omb, message_file=message, bot="ceo", timeout=5, finished_at="2026-12-18T00:01:00Z", runner=runner), "thread-1")
            self.assertEqual(len(calls), 1)

    def test_real_subprocess_run_and_events(self):
        conn = base()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            script = root / "fake_omb.py"
            script.write_text(
                "import json, sys\n"
                "from pathlib import Path\n"
                "journal = Path(sys.argv[1]) if False else None\n"
                "if 'events' in sys.argv:\n"
                "    print(json.dumps({'message_id': 'm1'}))\n"
                "    raise SystemExit(0)\n"
                "send = sys.argv[sys.argv.index('--send-id') + 1]\n"
                "print(json.dumps({'thread_id': 'thr-' + send}))\n"
            )
            # The transport execs the file directly, so it needs a shebang.
            script.write_text("#!/usr/bin/env python3\n" + script.read_text())
            script.chmod(0o755)
            message = root / "message.txt"
            message.write_text("hello\n")
            self.assertEqual(
                run_once(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T01:00:00Z", bin_path=script, message_file=message),
                "e1",
            )
            self.assertEqual(conn.execute("SELECT thread_id FROM events").fetchone()[0], "thr-" + send_id("e1"))
            rows = read_events(script, 5)
            self.assertEqual(rows, [{"message_id": "m1"}])

    def test_failure_retries_once_then_lands_in_the_dead_letter(self):
        conn = base()

        def runner(argv, timeout):
            return subprocess.CompletedProcess(argv, 1, "", "boom")

        with tempfile.TemporaryDirectory() as raw:
            omb, message = _files(Path(raw))
            kwargs = {"bin_path": omb, "message_file": message, "runner": runner}
            self.assertEqual(run_once(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T01:00:00Z", **kwargs), "e1")
            self.assertEqual(conn.execute("SELECT state, attempt FROM events").fetchone(), ("queued", 1))
            self.assertEqual(run_once(conn, "daemon", "2026-12-18T00:02:00Z", "2026-12-18T01:00:00Z", **kwargs), "e1")
            self.assertEqual(conn.execute("SELECT state FROM events").fetchone()[0], "failed")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM events").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT exit_code FROM dead_letters").fetchone()[0], 1)

    def test_timeout_is_exit_4_and_the_row_remains(self):
        conn = base()

        def runner(argv, timeout):
            raise subprocess.TimeoutExpired(argv, timeout)

        with tempfile.TemporaryDirectory() as raw:
            omb, message = _files(Path(raw))
            run_once(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T01:00:00Z", bin_path=omb, message_file=message, runner=runner)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM events").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT exit_code FROM events").fetchone()[0], 4)

    def test_heartbeat_extends_the_lease_during_the_send(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            db = root / "tracker.db"
            conn = connect(db)
            conn.executescript(CORE.read_text())
            conn.executescript(RUN.read_text())
            conn.executescript(SENDS.read_text())
            conn.execute("INSERT INTO events (id, kind, created_at) VALUES ('e1', 'plan', '2026-12-18T00:00:00Z')")
            omb, message = _files(root)

            def runner(argv, timeout):
                time.sleep(0.3)
                return subprocess.CompletedProcess(argv, 0, json.dumps({"thread_id": "thr-e1"}), "")

            run_once(
                conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T00:10:00Z",
                bin_path=omb, message_file=message, runner=runner, heartbeats=["2026-12-18T05:00:00Z"],
            )
            self.assertEqual(conn.execute("SELECT lease_until FROM events").fetchone()[0], "2026-12-18T05:00:00Z")

    def test_paused_and_stop_claim_nothing(self):
        conn = base()
        conn.execute("UPDATE system_controls SET value = '1' WHERE key = 'paused'")
        calls = []
        with tempfile.TemporaryDirectory() as raw:
            omb, message = _files(Path(raw))
            self.assertIsNone(run_once(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T01:00:00Z", bin_path=omb, message_file=message, runner=lambda argv, timeout: calls.append(argv)))
            self.assertEqual(calls, [])
        conn.execute("UPDATE system_controls SET value = '0' WHERE key = 'paused'")
        conn.execute("DELETE FROM events")
        stop = threading.Event()
        with tempfile.TemporaryDirectory() as raw:
            omb, message = _files(Path(raw))
            thread = threading.Thread(target=serve, args=(conn, stop, "daemon", 30), kwargs={"bin_path": omb, "message_file": message, "runner": _ok("x")})
            thread.start()
            stop.set()
            thread.join(2)
            self.assertFalse(thread.is_alive())

    def test_cli_once_uses_the_subprocess(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            db = root / "tracker.db"
            conn = connect(db)
            for path in (CORE, RUN, SENDS):
                conn.executescript(path.read_text())
            conn.execute("INSERT INTO events (id, kind, created_at) VALUES ('e1', 'plan', '2026-12-18T00:00:00Z')")
            conn.close()
            script = root / "fake_omb.py"
            script.write_text("#!/usr/bin/env python3\nimport json, sys\nsend = sys.argv[sys.argv.index('--send-id') + 1]\nprint(json.dumps({'thread_id': 'thr-' + send}))\n")
            script.chmod(0o755)
            message = root / "message.txt"
            message.write_text("hello\n")
            code = main(["--db", str(db), "--once", "--no-migrate", "--omb", str(script), "--message-file", str(message), "--now", "2026-12-18T00:00:00Z", "--lease-until", "2026-12-18T01:00:00Z"])
            self.assertEqual(code, 0)
            check = connect(db)
            self.assertEqual(check.execute("SELECT thread_id FROM events").fetchone()[0], "thr-" + send_id("e1"))

    def test_dead_lease_returns_to_queue_without_losing_the_row(self):
        conn = base()
        claim(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T00:10:00Z")
        self.assertEqual(reclaim(conn, "2026-12-18T00:11:00Z"), 1)
        self.assertEqual(conn.execute("SELECT state FROM events").fetchone()[0], "queued")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM events").fetchone()[0], 1)

    def test_paused_stops_claims(self):
        conn = base()
        conn.execute("UPDATE system_controls SET value = '1' WHERE key = 'paused'")
        self.assertIsNone(claim(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T01:00:00Z"))


class RunSideTest(unittest.TestCase):
    def test_loop_incident_and_duplicate_event_rules(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(RUN.read_text())
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO loops (id, state) VALUES ('l1', 'tripped')")
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO incidents (id, closed_at) VALUES ('i1', '2026-12-18T00:00:00Z')")
        conn.execute("INSERT INTO inbound_events (id) VALUES ('same')")
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO inbound_events (id) VALUES ('same')")


if __name__ == "__main__":
    unittest.main()
