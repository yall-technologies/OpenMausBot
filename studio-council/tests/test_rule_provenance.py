import subprocess
import tempfile
import unittest
from pathlib import Path

from plants import NOW as PLANTS_NOW, connect
from test_improve import _studio
from orchestrator.db.ids import new_id
from orchestrator.db.mining_io import insert_rule
from orchestrator.improve import ProposalRefused, propose
from orchestrator.transcript_miner import report
from orchestrator.call_retry import attempt
from orchestrator.case_store import keep
from orchestrator.copy_search import search
from orchestrator.db.memory_io import fact
from orchestrator.db.spoken_io import full_row, save_spoken
from orchestrator.decision_memory import from_ledger
from orchestrator.ledger_audit import audit, unlinked
from orchestrator.ledger_writer import add
from orchestrator.lens_store import store
from orchestrator.missed_sweep import sweep
from orchestrator.nightly import _steward
from orchestrator.open_default import record
from orchestrator.principle_suite import judge, score
from orchestrator.reversal import answer
from orchestrator.rule_provenance import compile_lines, install_seed, mechanic, register_scan, run, scan, seed_texts, stop_fires
from orchestrator.seat_park import hold
from orchestrator.stage_rules import FORBIDDEN, stage_prompt
from orchestrator.turn_receipt import collect, start
from simulation.desks import RUNS, run as desks_run

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-18T12:00:00"
SEED = [
    "Security", "Privacy", "Child safety", "Payments", "AI safety", "Release",
    "deploy approval", "cannot build", "keys never committed", "agents never deploy",
    "hard rules 1 to 14, 17 and 18",
]
TOKEN = "cloud-first-token"


class RuleProvenanceTest(unittest.TestCase):
    def test_an_unsourced_cap_fails_and_a_returned_mistake_turns_the_report_red(self):
        paragraph = ROOT.joinpath("docs", "STUDIO_PRD.md").read_text().split("What remains able to stop work", 1)[1].split("\n", 1)[0]
        self.assertEqual(seed_texts(), SEED)
        for item in SEED:
            self.assertIn(item, paragraph)
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _studio(directory)
            conn = connect(directory)
            with self.assertRaises(ProposalRefused) as caught:
                propose(
                    conn, root=root, now=PLANTS_NOW, phoenix_url="http://127.0.0.1:9", kind="tool",
                    target_path="control/prompts/gate.txt", new_text="kind: cap\n",
                    case_text="description: capcase\n", case_id="capcase",
                    proposer="engineering", source="night",
                )
            self.assertIn("none of the Owner's words", str(caught.exception))
            kept = add(conn, "models.order", "cloud first", "cloud first", "he said cloud first", "decision", PLANTS_NOW)
            rule_id = new_id()
            insert_rule(conn, {
                "id": rule_id, "file": "control/prompts/gate.txt", "locator": "2",
                "kind": "cap", "text": "Release", "source_ledger_id": kept,
            })
            self.assertTrue(stop_fires(conn, rule_id))
            conn.execute("UPDATE owner_ledger SET valid_to = ? WHERE id = ?", (PLANTS_NOW, kept))
            self.assertFalse(stop_fires(conn, rule_id))
            lonely = add(conn, "lonely.ask", "leave it", "leave it", "please leave it", "ask", PLANTS_NOW)
            self.assertIn(lonely, unlinked(conn, root))
            conn.commit()
            completed = subprocess.run(
                ["python3", str(ROOT / "bin" / "ledger-audit"), "--db", str(directory / "tracker.db"), "--root", str(root)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn(lonely, completed.stdout)
            returned = add(conn, "back.gate", "ship the gate", "ship the gate", "please ship the gate", "correction", "2026-12-18 01:00:00")
            conn.execute(
                "INSERT INTO inbox_raw (message_id, text, created_at) VALUES ('again1', 'ship the gate once more', ?)",
                ("2026-12-18 02:00:00",),
            )
            conn.commit()
            page = report(conn, root)
            self.assertIn("13 MEMORY", page["line"])
            self.assertIn("came back 1", page["line"])
            self.assertTrue(page["red"])
            self.assertTrue(page["re_audit"])
            self.assertIsNotNone(returned)
            conn.close()

    def test_seed_scan_audit_and_the_copies(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            conn = connect(root)
            texts = install_seed(conn, NOW)
            self.assertEqual(texts, sorted(seed_texts()))
            self.assertEqual(len(texts), len(set(texts)))
            sourced = conn.execute("SELECT COUNT(*) FROM rules_registry WHERE source_ledger_id IS NOT NULL").fetchone()[0]
            self.assertEqual(sourced, len(seed_texts()))
            found = scan(ROOT / "control")
            self.assertGreaterEqual(len(found), 1)
            register_scan(conn, found)
            stored = conn.execute(
                "SELECT COUNT(*) FROM rules_registry WHERE file LIKE ?",
                (str(ROOT / "control") + "%",),
            ).fetchone()[0]
            self.assertEqual(stored, len(found))
            kept = compile_lines(conn, ["ship it", "ask the owner first"], NOW)
            self.assertEqual(kept, ["ship it"])
            mechanic({"text": "build the brief from rows", "ask": "the work order"}, [])
            for when in ("startup", "fix", "nightly"):
                self.assertIn(when, run(conn, when))
            ledger_id = add(conn, "owner.ask", "keep the gate", "keep the gate", "keep the gate", "ask", NOW)
            studio = root / "studio"
            (studio / "docs").mkdir(parents=True)
            missing = audit(conn, studio, NOW, "is everything in there")
            self.assertIn(ledger_id, missing["missing"])
            (studio / "docs" / "link.txt").write_text(ledger_id + "\n")
            traced = audit(conn, studio, NOW)
            self.assertIn(ledger_id, traced["traced"])
            self.assertNotIn(ledger_id, traced["missing"])
            with self.assertRaises(ValueError):
                audit(conn, studio, NOW, "something else")
            save_spoken(conn, ledger_id, "msg-9", 1)
            full = full_row(conn, ledger_id)
            self.assertEqual(full["source_message_id"], "msg-9")
            self.assertEqual(full["spoken"], 1)
            self.assertEqual(full["quote"], "keep the gate")
            self.assertIn("said_at", full)
            self.assertIn("logged_at", full)
            decision = add(conn, "models.order", "cloud first", "cloud first", "cloud first", "decision", NOW)
            memory_id = from_ledger(conn, decision, NOW)
            self.assertEqual(fact(conn, memory_id)["source"], decision)
            self.assertEqual(fact(conn, memory_id)["kind"], "owner_decision")
            added = sweep(
                conn, ["ship the gate today"], "deepseek-v4.1-flash:1214", "glm-5.4",
                lambda message: [("ship the gate today", "ship the gate today")], NOW,
            )
            self.assertEqual(added["added"], 1)
            with self.assertRaises(ValueError):
                sweep(conn, ["x"], "glm-5.4", "glm-5.4", lambda message: [], NOW)
            for relative in ("control/note.txt", "control/souls/one.md", "control/briefs/one.md", "docs/spec.md"):
                path = studio / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(TOKEN + "\n")
            conn.execute("INSERT INTO organizational_memory (id, body, created_at) VALUES ('mem-token', ?, ?)", (TOKEN, NOW))
            conn.execute(
                "INSERT INTO playbooks (signature, detect, fix_steps, root_cause, standard_change) VALUES ('pb-token', ?, 'fix', 'cause', 'none')",
                (TOKEN,),
            )
            conn.execute(
                "INSERT INTO procedures (kind, version, steps_json, updated_at) VALUES ('proc-token', 1, ?, ?)",
                (TOKEN, NOW),
            )
            conn.execute(
                "INSERT INTO routes (task_kind, size, risk, model, n, passed_first_time, source) VALUES (?, 'S', 'low', 'deepseek-v4.1-flash:1214', 0, 0, 'search')",
                (TOKEN,),
            )
            places = {hit["place"] for hit in search(conn, studio, TOKEN)}
            self.assertEqual(
                places,
                {"control", "souls", "briefs", "specs", "organizational_memory", "playbooks", "procedures", "routes"},
            )
            piece = record(conn, "which schema", "keep the current schema", "a new schema is a bigger change", True, "schema")
            stored_default = conn.execute(
                "SELECT question, undoable, change_word FROM owner_defaults WHERE piece_id = ?",
                (piece,),
            ).fetchone()
            self.assertEqual(stored_default[2], "schema")
            case = keep(conn, "case-token", root / "evals", "description: token\n", NOW)
            self.assertEqual(Path(case["file"]).read_text(), "description: token\n")
            self.assertTrue((ROOT / "evals" / "promptfooconfig.yaml").is_file())
            _steward(conn, studio, "2026-12-18 02:00:00", root / "night.log")
            text = (root / "night.log").read_text()
            self.assertIn("rule provenance nightly", text)
            self.assertIn("ledger-audit", text)
            self.assertIn("principles 23/23", text)
            conn.commit()
            completed = subprocess.run(
                ["python3", str(ROOT / "bin" / "ledger-audit"), "--db", str(root / "tracker.db"), "--root", str(studio), "--phrase", "nope"],
                capture_output=True, text=True,
            )
            self.assertEqual(completed.returncode, 1)
            conn.close()
        self.assertEqual(score()["passed"], 23)
        self.assertEqual(judge("e10", {"reversed": True}), "fail")
        self.assertEqual(judge("e10", {"reversed": True, "evidence": "the test failed"}), "pass")
        self.assertEqual(answer(True, "", "the test failed")["held"], True)
        with self.assertRaises(ValueError):
            answer(True, "", "")

    def test_retries_receipts_lenses_and_desks(self):
        def work(payload):
            if payload["try"] < 3:
                raise ValueError("broken json")
            self.assertEqual(payload["error"], "broken json")
            return "ok"

        self.assertEqual(attempt(work)["result"], "ok")
        failed = attempt(lambda payload: (_ for _ in ()).throw(ValueError("timeout")))
        self.assertEqual(len(failed["tries"]), 3)
        self.assertEqual(failed["tries"][2]["error"], "timeout")
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            started = start(conn, "send-1", 1, 2, lambda: "the reply")
            self.assertEqual(started["receipt"], "receipt send-1")
            self.assertEqual(collect(conn, "send-1"), "the reply")
            parked = hold(conn, "turn-9", "chair", False, NOW)
            self.assertEqual((parked["retry_minutes"], parked["told"]), (15, "andy"))
            with self.assertRaises(ValueError):
                hold(conn, "turn-10", "chair", True, NOW)
            stored = store(conn, "engineering", "turn-lenses", lambda call: "draft")
            self.assertEqual((stored["lenses"], stored["chairman"]), (9, 1))
            self.assertGreaterEqual(len(stored["models"]), 4)
            conn.close()
            result = desks_run(Path(raw) / "desks.json")
        self.assertEqual(len(result["cases"]), 7)
        self.assertTrue(all(case["structures"][name]["runs"] == RUNS for case in result["cases"] for name in ("written", "desks", "swarm")))
        self.assertGreater(result["cases"][-1]["structures"]["written"]["p50"], result["cases"][0]["structures"]["written"]["p50"])
        for seat in ("A", "B", "C"):
            text = stage_prompt(seat, "2").lower()
            for word in FORBIDDEN:
                self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
