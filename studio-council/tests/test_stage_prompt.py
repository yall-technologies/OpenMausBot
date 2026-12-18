import sqlite3
import unittest
from pathlib import Path

from orchestrator.conduct import card
from orchestrator.db.turn_stage_store import write_stage
from orchestrator.council.stage_prompt import REPLY, WARNING, stage_prompt
from orchestrator.stage_rules import blind_packet, send_back, verdict

CORE = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019c_track1_core.sql"


class StagePromptTest(unittest.TestCase):
    def test_prompt_parts_and_a_stored_turn(self):
        text = stage_prompt(
            "A", "1", council="design", owner_card="Build the studio (L-1)", material="change the gate",
            task="Review the gate.", schema='{"position": "string"}', example='{"position": "hold"}',
        )
        self.assertTrue(text.startswith("design. Stage 1. Architecture and Pragmatist."))
        self.assertEqual(text.count("Review the gate."), 1)
        self.assertLess(text.splitlines()[0].count("."), 8)
        self.assertIn("Build the studio (L-1)", text)
        self.assertIn(card().splitlines()[0], text)
        self.assertLess(text.index("change the gate"), text.index("Review the gate."))
        self.assertIn(WARNING, text)
        self.assertTrue(text.endswith(REPLY))
        self.assertNotIn("deepseek", text.lower())
        packet = blind_packet({"A": "hold", "B": "change", "C": "stop"})
        self.assertNotIn("deepseek", str(packet).lower())
        self.assertNotIn("'A'", str(packet["B"]))
        conn = sqlite3.connect(":memory:")
        conn.executescript(CORE.read_text())
        models = {"A": "deepseek-v4.1-flash:1214", "B": "glm-5.4", "C": "minimax-m3.1-flash", "chair": "kimi-k3.1-pro"}
        for stage in (1, 2, 3):
            for seat in ("A", "B", "C"):
                write_stage(conn, "t1", stage, seat, models[seat], "row", "valid", None, 1)
        write_stage(conn, "t1", 4, "chair", models["chair"], "rule", "valid", None, 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM turn_stages WHERE seat != 'chair'").fetchone()[0], 9)
        self.assertEqual(len({row[0] for row in conn.execute("SELECT model FROM turn_stages")}), 4)
        kept = verdict({"A": "hold"}, {"A": "hold"}, [{"point": "keep the check", "refuted": False}])
        self.assertIn("keep the check", kept["putt"])
        returned = send_back("nothing about the check", kept["kept"])
        self.assertTrue(returned["send_back"])
        self.assertTrue(returned["once"])


if __name__ == "__main__":
    unittest.main()
