import sqlite3
import tempfile
import unittest
from pathlib import Path

from orchestrator.db.extract_log import count_outcome
from orchestrator.db.list_ledger import close_row, list_rows
from orchestrator.ledger_writer import add, cite_topic, extract, note_empty, route_extract
from orchestrator.owner_card import lead, render, usable
from orchestrator.trace_seed import seed

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "db" / "migrations" / "0019_owner_ledger.sql"
FRESH = ROOT / "db" / "migrations" / "0019e_fresh_state.sql"
PRD = ROOT / "docs" / "STUDIO_PRD.md"
WHEN = "2026-12-18T00:00:00"


def part_numbers(text: str) -> list[tuple[int, str]]:
    start = text.index("# PART 5")
    body = []
    for line in text[start:].splitlines()[1:]:
        if line.startswith("# ") and not line.startswith("##"):
            break
        body.append(line)
    found = []
    for line in body:
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and cells[0].isdigit():
            found.append((int(cells[0]), cells[1]))
    return found


class LedgerTest(unittest.TestCase):
    def test_seed_card_and_the_refusals(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(LEDGER.read_text())
        conn.executescript(LEDGER.with_name("0019a_owner_terms_columns.sql").read_text())
        conn.executescript(FRESH.read_text())
        with self.assertRaises(ValueError):
            add(conn, "models.order", "cloud first", "not in the message", "use the cloud models", "decision", WHEN)
        kept = add(conn, "models.order", "cloud first", "cloud first", "he said cloud first", "decision", WHEN)
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM owner_ledger WHERE id = ?", (kept,))
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("UPDATE owner_ledger SET quote = 'changed' WHERE id = ?", (kept,))
        with self.assertRaises(ValueError):
            add(conn, "bad.kind", "no", "no", "no", "note", WHEN)
        made = seed(conn, PRD.read_text(), WHEN)
        wanted = part_numbers(PRD.read_text())
        self.assertGreaterEqual(len(wanted), 80)
        self.assertEqual(wanted[0][0], 1)
        self.assertIn("chat an idea", wanted[0][1])
        self.assertEqual(made, len(wanted))
        stored = {row["topic"]: row["quote"] for row in list_rows(conn)}
        for number, words in wanted:
            self.assertEqual(stored[f"trace.{number}"], words)
        with self.assertRaises(ValueError):
            extract("qwen3-8b")
        routed = route_extract(
            [{"model": "glm-5.4", "passed": 40, "n": 50}, {"model": "qwen3-8b", "passed": 50, "n": 50}],
            council="office",
        )
        self.assertEqual(routed["task_kind"], "ledger_extract")
        self.assertEqual(routed["risk"], "high")
        self.assertNotEqual(routed["model"], "qwen3-8b")
        note_empty(conn, "empty-1", WHEN)
        self.assertEqual(count_outcome(conn, "no_statement"), 1)
        card = Path(tempfile.mkdtemp()) / "owner_card.md"
        sections = (
            ("building.goal", "Build the studio"),
            ("models.order", "Cloud models first"),
            ("principle.putt", "One finished recommendation"),
            ("stack.one", "One stack"),
            ("voice.plain", "Say it plain"),
        )
        first = ""
        for topic, statement in sections:
            add(conn, topic, statement, statement, statement, "fact", WHEN, core=1, card_path=card)
            written = card.read_text()
            self.assertNotEqual(written, first)
            first = written
        self.assertLessEqual(len(written.split()), 400)
        titles = [line.split(":", 1)[0] for line in written.splitlines()]
        self.assertEqual(titles, [
            "What we are building and why",
            "The model order",
            "The principles",
            "The stack",
            "How he talks",
        ])
        for line in written.splitlines():
            self.assertTrue(line.rstrip().endswith(")"))
        principle = add(conn, "principle.accuracy", "accuracy over speed", "accuracy over speed", "accuracy over speed", "principle", WHEN)
        self.assertEqual(conn.execute("SELECT core FROM owner_ledger WHERE id = ?", (principle,)).fetchone()[0], 1)
        cited = add(conn, "cited.week", "the week row", "the week row", "the week row", "fact", WHEN)
        self.assertEqual(cite_topic(conn, "cited.week", 4), 0)
        self.assertEqual(cite_topic(conn, "cited.week", 5), 1)
        self.assertEqual(conn.execute("SELECT core FROM owner_ledger WHERE id = ?", (cited,)).fetchone()[0], 1)
        old = add(conn, "voice.old", "the old line", "the old line", "the old line", "fact", WHEN, core=1)
        close_row(conn, old, kept, WHEN)
        rows = list_rows(conn)
        self.assertNotIn(old, [row["id"] for row in usable(rows)])
        packed = lead(written.strip(), [row["statement"] for row in usable(rows)])
        brief = {"task": "ship", "rows": usable(rows)}
        order = lead(written.strip(), ["work order"])
        self.assertEqual(packed[0], written.strip())
        self.assertEqual(order[0], written.strip())
        self.assertNotIn(old, [row["id"] for row in brief["rows"]])
        with self.assertRaises(ValueError):
            render([{"core": 1, "topic": "building.huge", "statement": "word " * 401, "id": "huge"}])
        conn.close()


if __name__ == "__main__":
    unittest.main()
