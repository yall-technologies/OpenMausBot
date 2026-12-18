import sqlite3
import unittest
from pathlib import Path

from orchestrator.db.list_terms import list_terms
from orchestrator.intake_terms import map_heard
from orchestrator.ledger_writer import add

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "db" / "migrations" / "0019_owner_ledger.sql"
TERMS = ROOT / "db" / "migrations" / "0019b_owner_terms.sql"
HEARD = {
    "Olama": "Ollama",
    "Hermosi": "Hormozi",
    "Layla Hermosi": "Hormozi",
    "Hermosi / Layla Hermosi": "Hormozi",
    "Mouse": "MausBot",
    "Miles Bot": "MausBot",
    "Mass bot": "MausBot",
    "Mouse / Miles Bot / Mass bot": "MausBot",
    "Force GPT": "HorseGPT",
    "Super base": "Supabase",
    "Colossal": "Colossus",
    "6-inch butt": "6-inch putt",
    "synchrony": "sycophancy",
    "Eternal Command": "Terminal command",
    "Jensen Howe": "Jensen Huang",
    "not scribe": "Slack (a search for the word Slack)",
}


class OwnerTermsTest(unittest.TestCase):
    def test_every_heard_word_maps_and_the_quote_stays(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(LEDGER.read_text())
        conn.executescript(LEDGER.with_name("0019a_owner_terms_columns.sql").read_text())
        conn.executescript(TERMS.read_text())
        stored = dict(conn.execute("SELECT heard, means FROM owner_terms WHERE state = 'confirmed'"))
        for heard, means in HEARD.items():
            self.assertEqual(stored[heard], means, heard)
        unknown = dict(conn.execute("SELECT heard, means FROM owner_terms WHERE state = 'unknown'"))
        self.assertEqual(unknown["Grok stones"], "")
        self.assertEqual(unknown["pat it around"], "")
        self.assertEqual(conn.execute("SELECT state FROM owner_terms WHERE heard = 'kernels'").fetchone()[0], "guessed")
        source = "please use Olama tonight"
        add(conn, "models.order", "Use Ollama", "use Olama tonight", source, "fact", "2026-12-18T00:00:00Z")
        self.assertEqual(conn.execute("SELECT quote FROM owner_ledger").fetchone()[0], "use Olama tonight")
        self.assertIn("Ollama", map_heard(source, list_terms(conn)))
        self.assertEqual(map_heard("Grok stones", list_terms(conn)), "Grok stones")
        columns = {row[1] for row in conn.execute("PRAGMA table_info(owner_terms)")}
        self.assertTrue({"term", "heard_as", "meaning", "state", "ledger_id"} <= columns)
        self.assertEqual(
            [row[1] for row in conn.execute("PRAGMA table_info(owner_defaults)")],
            ["piece_id", "question", "choice", "why", "undoable", "change_word", "state", "ledger_id"],
        )
        self.assertEqual(
            [row[1] for row in conn.execute("PRAGMA table_info(owner_claims)")],
            ["piece_id", "claim", "checked_against", "result"],
        )


if __name__ == "__main__":
    unittest.main()
