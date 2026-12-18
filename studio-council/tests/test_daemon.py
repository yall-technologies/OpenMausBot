import sqlite3
import tempfile
import unittest
from pathlib import Path

from orchestrator.states import claim, reclaim
from orchestrator.studio_daemon import run_once

CORE = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0001_studio_core.sql"
RUN = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0014_run_side.sql"


def base() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(CORE.read_text())
    conn.executescript(RUN.read_text())
    conn.execute(
        "INSERT INTO events (id, kind, created_at) VALUES ('e1', 'plan', '2026-12-18T00:00:00Z')"
    )
    return conn


class DaemonTest(unittest.TestCase):
    def test_claim_once_and_restart_does_not_double(self):
        conn = base()
        calls = []

        def omb(event_id):
            calls.append(event_id)
            return "thread-1"

        self.assertEqual(run_once(conn, "daemon", "2026-12-18T00:00:00Z", "2026-12-18T01:00:00Z", omb), "e1")
        self.assertIsNone(claim(conn, "daemon", "2026-12-18T00:01:00Z", "2026-12-18T01:00:00Z"))
        self.assertIsNone(run_once(conn, "daemon", "2026-12-18T00:02:00Z", "2026-12-18T01:00:00Z", omb))
        self.assertEqual(calls, ["e1"])
        self.assertEqual(conn.execute("SELECT thread_id FROM events").fetchone()[0], "thread-1")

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
