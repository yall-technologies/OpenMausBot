import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

from orchestrator.db.connect import connect
from orchestrator.db.ids import new_id
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.db.output_store import save_output
from orchestrator.race import account_lines, card_errors, missing_accounts, queue, race_errors
from orchestrator.skills import all_enabled, needs_reapply, skill_entries, stamp

ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "db" / "migrations" / "0001_studio_core.sql"
SQL_MARKERS = ("CREATE TABLE", "INSERT INTO", "SELECT ", "UPDATE ", "DELETE FROM")


class RunSideTest(unittest.TestCase):
    def test_skills_are_enabled_and_a_change_asks_for_apply_again(self):
        entries = skill_entries((ROOT / "control" / "studio-team.yaml").read_text())
        self.assertTrue(all_enabled(entries))
        self.assertFalse(all_enabled([{"file": "a.md", "enabled": False}]))
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            playbook = root / "control" / "skills"
            playbook.mkdir(parents=True)
            target = playbook / "one.md"
            target.write_text("one")
            rows = [{"file": "control/skills/one.md", "enabled": True}]
            before = stamp(rows, root)
            target.write_text("two")
            self.assertTrue(needs_reapply(before, stamp(rows, root)))

    def test_account_inventory_has_the_seven_lines(self):
        text = (ROOT / "control" / "accounts.txt").read_text()
        self.assertEqual(missing_accounts(text), [])
        self.assertEqual(len(account_lines(text)), 7)
        self.assertIn("payments", missing_accounts("uptime: absent\n"))

    def test_race_file_and_due_card_queue(self):
        race = {
            "goal": "idea in",
            "date": "2027-04-19",
            "set_by": "PRD default",
            "price_per_year": {"default": "UNKNOWN"},
            "done_checks": ["verified"],
        }
        self.assertEqual(race_errors(race), [])
        cards = [
            {"name": "due", "lead_days": 1, "needed_by": "2020-01-10", "stage": "later"},
            {"name": "waiting", "lead_days": 1, "needed_by": "2099-01-10", "stage": "live"},
        ]
        self.assertEqual(card_errors(cards), [])
        self.assertEqual(queue(cards, date(2026, 12, 18))[0]["name"], "due")

    def test_seeded_long_lead_cards_have_both_dates(self):
        import json
        race = json.loads((ROOT / "control" / "race.json").read_text())
        cards = json.loads((ROOT / "control" / "long_lead.json").read_text())["cards"]
        self.assertEqual(race_errors(race), [])
        self.assertEqual(card_errors(cards), [])
        self.assertGreaterEqual(len(cards), 6)

    def test_db_functions_and_no_sql_outside_db(self):
        self.assertEqual(len(new_id()), 36)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            digest = save_output(root / "out", b"proof")
            self.assertEqual((root / "out" / digest).read_bytes(), b"proof")
            db = root / "tracker.db"
            conn = connect(db)
            conn.executescript(MIGRATION.read_text())
            insert_workspace(conn, "app1", "App", "One idea", "/tmp/app", "app/app1", "2026-12-18T00:00:00Z")
            self.assertEqual(conn.execute("SELECT slug FROM workspaces").fetchone()[0], "app1")
            conn.close()
        offenders = []
        for folder in (ROOT / "orchestrator", ROOT / "bin"):
            for path in folder.rglob("*"):
                if not path.is_file() or "/db/" in str(path) or "__pycache__" in path.parts:
                    continue
                text = path.read_text(errors="ignore")
                if any(marker in text for marker in SQL_MARKERS):
                    offenders.append(str(path))
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
