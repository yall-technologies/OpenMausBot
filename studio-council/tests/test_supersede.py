import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from orchestrator.db.list_ledger import current, history
from orchestrator.db.memory_body import hits
from orchestrator.db.pair_log import labels_for, sources
from orchestrator.ledger_writer import add
from orchestrator.supersede import close_sweep, label_pair, replay, sweep

ROOT = Path(__file__).resolve().parents[1]
MESSAGE = "they're cloud… models, and then they fall back to some local models"


class SupersedeTest(unittest.TestCase):
    def test_the_old_local_first_row_is_replaced_and_history_keeps_it(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            for folder in ("control", "souls", "brief_templates", "playbooks", "procedures"):
                (studio / folder).mkdir(parents=True)
            (studio / "control" / "routing.txt").write_text("local first\n")
            (studio / "souls" / "office.md").write_text("local first in the soul\n")
            conn = connect(directory)
            conn.execute(
                "INSERT INTO organizational_memory (id, body, trust, created_at) VALUES ('mem1', 'local first', 'current', ?)",
                (NOW,),
            )
            old = add(conn, "models.order", "local first", "local first", "the control file says local first", "decision", "2026-12-17T00:00:00")
            new = add(conn, "models.order", "cloud first", MESSAGE, MESSAGE, "correction", NOW)
            same_family = label_pair(conn, old, new, "replaces", extractor="glm-5.4", labeler="kimi-k3.1-pro")
            self.assertEqual(same_family["label"], "replaces")
            self.assertFalse(same_family["asked"])
            with self.assertRaises(ValueError):
                label_pair(conn, old, new, "replaces", extractor="glm-5.4", labeler="glm-5.4")
            result = sweep(conn, studio, "local first", "cloud first", new, NOW)
            self.assertGreaterEqual(result["fixed"], 3)
            self.assertIn(new, (studio / "control" / "routing.txt").read_text())
            self.assertNotIn("local first", (studio / "control" / "routing.txt").read_text())
            self.assertEqual(hits(conn, "local first")[0]["trust"], "superseded")
            self.assertTrue((studio / "evals" / "cases" / "proposed" / f"{result['case_id']}.yaml").is_file())
            self.assertEqual(replay(conn, "what is the routing order?"), "cloud first")
            self.assertNotIn(old, [row["id"] for row in current(conn)])
            replaced = history(conn, "models.order")[0]
            self.assertEqual(replaced["id"], old)
            self.assertEqual(replaced["superseded_by"], new)
            self.assertTrue(replaced["valid_to"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0], 1)
            with self.assertRaises(ValueError):
                close_sweep(conn, new, result["fixed"], result["fixed"] - 1, result["case_id"], NOW)
            close_sweep(conn, new, result["fixed"], result["fixed"], result["case_id"], NOW)
            other = add(conn, "models.side", "local first", "local first", "local first again", "fact", NOW)
            newer = add(conn, "models.side", "cloud first too", "cloud first too", "cloud first too", "fact", NOW)
            unsure = label_pair(conn, other, newer, "unsure", extractor="deepseek-v4.1-flash:1214", labeler="glm-5.4")
            self.assertEqual(unsure["log"], "replaced_unsure")
            self.assertFalse(unsure["asked"])
            self.assertEqual(labels_for(conn, other)[0][0], "replaced_unsure")
            kept = add(conn, "models.keep", "cloud first", "cloud first", "cloud first", "fact", NOW)
            same = label_pair(conn, kept, None, "same", extractor="kimi-k3.1-pro", labeler="minimax-m3.1-flash", message_id="msg-2")
            self.assertFalse(same["insert"])
            self.assertEqual(sources(conn, kept), ["msg-2"])
            refined = add(conn, "models.refine", "cloud first detail", "cloud first detail", "cloud first detail", "fact", NOW)
            both = label_pair(conn, kept, refined, "refines", extractor="glm-5.4", labeler="deepseek-v4.1-flash:1214")
            self.assertTrue(both["both_current"])
            self.assertIn(kept, [row["id"] for row in current(conn)])
            self.assertIn(refined, [row["id"] for row in current(conn)])
            conn.commit()
            completed = subprocess.run(
                ["python3", str(ROOT / "bin" / "ledger"), "--db", str(directory / "tracker.db"), "--history", "models.order"],
                capture_output=True, text=True, check=True,
            )
            self.assertIn(old, completed.stdout)
            self.assertIn("local first", completed.stdout)
            conn.close()


if __name__ == "__main__":
    unittest.main()
