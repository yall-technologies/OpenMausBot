import sqlite3
import unittest
from pathlib import Path

from orchestrator.specialist_checks import CHECKS, RUN, counts, run

LEDGER = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0014_run_side.sql"
CASES = {
    "N-01": (
        {"reports": [{"age_hours": 1}], "bugs": [{"steps": ""}]},
        {"reports": [{"age_hours": 30, "owner": "andy"}], "bugs": [{"steps": "open it", "seen_failing": True}]},
    ),
    "N-02": ({"seen_minutes": 9}, {"seen_minutes": 4, "incident_id": "i1"}),
    "N-03": (
        {"probe_rows": [1], "worked": 1, "double_failure_alert": False, "jump_alert": True},
        {"probe_rows": [1, 1], "worked": 2, "double_failure_alert": True, "jump_alert": True},
    ),
    "N-04": ({"closed": True, "write_up": ""}, {"closed": True, "write_up": "the gate was open", "new_check": "N-04"}),
    "N-07": ({"weaknesses": [{"severity": "high", "age_days": 20}]}, {"weaknesses": [{"severity": "high", "age_days": 3}]}),
    "N-10": ({"keys": [{"days_left": 3}]}, {"keys": [{"id": "k1", "days_left": 40}]}),
    "N-13": ({"acted": False}, {"acted": True, "appeal": "appeal/1"}),
    "N-14": ({"processed": True}, {"processed": True, "counter_notice": True}),
    "N-15": ({"spf": True, "dkim": False, "dmarc": True, "inboxes": [True, True, True]}, {"spf": True, "dkim": True, "dmarc": True, "inboxes": [True, True, True]}),
    "N-18": ({"limit_pct": 85, "alert_before_80": False, "weekly_table": True}, {"limit_pct": 85, "alert_before_80": True, "weekly_table": True}),
    "N-22": (
        {"journeys": ["signup"], "articles": [], "shipped": [{"release_note": ""}]},
        {"journeys": ["signup"], "articles": ["signup"], "shipped": [{"release_note": "note-1"}]},
    ),
}


class SpecialistTest(unittest.TestCase):
    def test_eleven_live_and_armed_checks_fail_then_pass(self):
        self.assertEqual(counts(), {"live": 8, "armed": 3, "later": 16})
        self.assertEqual(len(RUN), 27)
        live_armed = [name for name, state in RUN if state in {"live", "armed"}]
        self.assertEqual(live_armed, list(CHECKS))
        for check_id, (bad, good) in CASES.items():
            self.assertEqual(run(check_id, bad), 10, check_id)
            self.assertEqual(run(check_id, good), 0, check_id)
        conn = sqlite3.connect(":memory:")
        conn.executescript(LEDGER.read_text())
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO incidents (id, closed_at) VALUES ('i1', '2026-12-18T00:00:00Z')")
        conn.execute(
            "INSERT INTO incidents (id, cause, check_ref, closed_at) VALUES ('i2', 'open gate', 'N-04', '2026-12-18T00:00:00Z')"
        )
        self.assertEqual(conn.execute("SELECT cause FROM incidents WHERE id = 'i2'").fetchone()[0], "open gate")
        conn.close()


if __name__ == "__main__":
    unittest.main()
