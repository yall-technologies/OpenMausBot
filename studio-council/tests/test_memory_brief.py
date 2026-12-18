import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from plants import connect
from orchestrator.bot_route import COUNCILS
from orchestrator.brief_rows import (
    cited_sections, compile_brief, hand_back, hear_owner, keep_transcript, learn, lesson_for,
    next_run, over_limit, say_about, standard, worker_input,
)
from orchestrator.db.memory_io import count_memory, fact, insert_memory
from orchestrator.db.state_facts import save_fact
from orchestrator.file_gate import decide, soul_ok
from orchestrator.hands_gate import load_config
from orchestrator.hook_install import after_hands, hold_refused, install
from orchestrator.memory_steward import archive_unused, merge_exact, recheck_aged, replace_topics, run
from orchestrator.night_house import run as house
from orchestrator.nightly import _steward
from orchestrator.scratch_sweep import sweep

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-18T12:00:00"


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, check=False, capture_output=True, text=True)


class MemoryBriefTest(unittest.TestCase):
    def test_rows_briefs_and_the_steward(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            insert_memory(conn, "m1", "fact", "gate", "the gate is local", "office", "ledger-1", "gate", NOW, "proven")
            self.assertEqual(keep_transcript(conn, "the gate is local"), "the gate is local")
            with self.assertRaises(ValueError):
                keep_transcript(conn, "a fact with no row")
            stored = fact(conn, "m1")
            self.assertEqual(stored["owner"], "office")
            self.assertEqual(stored["date"], NOW)
            self.assertEqual(stored["source"], "ledger-1")
            self.assertIsNone(stored["replaced_by"])
            with self.assertRaises(ValueError):
                compile_brief({
                    "task": "ship the gate", "tests": ["t1"], "catalog": [], "memory": ["m1"],
                    "ledger": [], "cards": ["conduct", "owner"], "transcript": "hidden",
                })
            brief = compile_brief({
                "task": "ship the gate", "tests": ["t1"], "catalog": [], "memory": ["m1"],
                "ledger": [], "cards": ["conduct", "owner"],
            })
            worker_input([{"id": "m1", "body": "the gate is local"}])
            with self.assertRaises(ValueError):
                worker_input([{"transcript": "the other worker said"}])
            self.assertEqual(next_run([{"id": "m1"}])["conversation"], [])
            learned = learn(conn, ["one", "two", "three", "four"], NOW, "office", "case-1")
            self.assertEqual(len(learned), 3)
            self.assertEqual(lesson_for(conn, "two"), [learned[1]])
            same = compile_brief({"task": "ship the gate", "tests": ["t1"], "catalog": [], "memory": ["m1"], "ledger": [], "cards": ["conduct", "owner"]})
            self.assertEqual(len(same["task"].split()), len(brief["task"].split()))
            insert_memory(conn, "d1", "fact", "dup", "same words", "office", "s", "dup", "2026-12-17T00:00:00", "proven")
            insert_memory(conn, "d2", "fact", "dup", "same words", "office", "s", "dup", NOW, "proven")
            self.assertEqual(merge_exact(conn), 1)
            self.assertEqual(fact(conn, "d2")["replaced_by"], "d1")
            insert_memory(conn, "old", "fact", "old", "first", "office", "s", "models.order", "2026-12-01T00:00:00", "proven")
            insert_memory(conn, "new", "fact", "new", "second", "office", "s", "models.order", NOW, "proven")
            self.assertEqual(replace_topics(conn), 1)
            self.assertEqual(fact(conn, "old")["replaced_by"], "new")
            save_fact(conn, "ports", "8002", "2026-12-01T00:00:00", "ops", 3600)
            self.assertEqual(recheck_aged(conn, NOW), ["ports"])
            before = count_memory(conn)
            insert_memory(conn, "idle", "fact", "idle", "unused fact", "office", "s", "idle.topic", NOW, "unproven")
            archived = archive_unused(conn, NOW)
            self.assertIn("idle", archived)
            self.assertEqual(count_memory(conn), before + 1)
            self.assertEqual(conn.execute("SELECT body FROM memory_archive WHERE memory_id = 'idle'").fetchone()[0], "unused fact")
            heard = hear_owner(conn, "keep the gate local", NOW)
            with self.assertRaises(ValueError):
                say_about(conn, heard, "he wanted a cloud gate")
            self.assertIn("keep the gate local", say_about(conn, heard, "he said keep the gate local"))
            prd = "## B1 Ask\n\nAsk first.\n\n## B2 Plan\n\nPlan next.\n"
            cited = cited_sections(prd, ["B1 Ask"], whole=False)
            self.assertIn("Ask first.", cited["sections"][0])
            self.assertNotIn("Plan next.", "\n".join(cited["sections"]))
            self.assertEqual(len(cited["hash"]), 64)
            with self.assertRaises(ValueError):
                cited_sections(prd, ["B1 Ask"], whole=True)
            agents = set(COUNCILS) | {"andy", "phone", "specialist", "loop", "eng-exec", "qa-exec", "ops-exec", "grok", "outside"}
            for agent in agents:
                handed = standard(agent, agents)
                self.assertIn("One living document", handed["conduct"])
                self.assertIn("What we are building", handed["owner"])
            self.assertIn("refused", decide("studio-council/extra/note.md"))
            once = hand_back(1, "the soul is over the limit")
            twice = hand_back(2, "the soul is over the limit")
            self.assertEqual(once["to"], "agent")
            self.assertEqual(twice["to"], "andy")
            self.assertFalse(once["stop"] or twice["stop"])
            for path in (ROOT / "control" / "souls").glob("*.md"):
                self.assertIsNone(soul_ok(path.read_text()))
                self.assertFalse(over_limit("soul", path.read_text()))
            config = load_config()
            self.assertEqual(config["backend"]["project"], "LLM Council")
            self.assertFalse(config["backend"]["new_project"])
            self.assertEqual(config["output"]["draft"], 4096)
            self.assertEqual(config["output"]["cross_check"], 2048)
            self.assertEqual(config["output"]["chairman"], 4096)
            self.assertEqual(config["output"]["chairman_top_up"], 8192)
            self.assertEqual(config["output"]["continuation"], 1)
            self.assertEqual(config["output"]["chairman_temperature"], 0.2)
            self.assertEqual(config["output"]["lens_temperature"], "model default")
            self.assertEqual(config["output"]["owner"], "ai-council")
            studio = Path(raw) / "studio"
            (studio / "reports").mkdir(parents=True)
            log = studio / "night.log"
            self.assertIn("memory steward ran", run(conn, NOW))
            _steward(conn, studio, "2026-12-18 02:00:00", log)
            self.assertIn("memory steward ran", log.read_text())
            conn.close()

    def test_the_file_gate_hook_scratch_and_docs(self):
        self.assertIn("docs allowlist", decide("docs/NEW_NOTE.md"))
        self.assertIsNone(decide("docs/STUDIO_PRD.md"))
        self.assertIsNone(decide("docs/build_log/009_0.4.txt"))
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            held = hold_refused(root, "docs/NEW_NOTE.md", "the note")
            self.assertTrue(held["continued"])
            self.assertTrue(held["held"])
            self.assertEqual(Path(held["path"]).read_text(), "the note")
            self.assertTrue(str(held["path"]).endswith("scratch/held/NEW_NOTE.md"))
            with self.assertRaises(ValueError):
                after_hands(["plans/plan_v2.md"])
            after_hands(["scratch/ok.md"])
            repo = root / "repo"
            repo.mkdir()
            _git(repo, "init", "-b", "main")
            _git(repo, "config", "user.email", "studio@example.com")
            _git(repo, "config", "user.name", "Studio")
            (repo / "scratch").mkdir()
            (repo / "scratch" / "seed.md").write_text("seed\n")
            _git(repo, "add", "scratch/seed.md")
            self.assertEqual(_git(repo, "commit", "-m", "seed").returncode, 0)
            install(repo, ROOT)
            (repo / "plans").mkdir()
            (repo / "plans" / "plan_v2.md").write_text("bad\n")
            _git(repo, "add", "plans/plan_v2.md")
            refused = _git(repo, "commit", "-m", "bad")
            self.assertNotEqual(refused.returncode, 0)
            copy = root / "copy"
            self.assertEqual(_git(repo, "worktree", "add", str(copy), "HEAD").returncode, 0)
            (copy / "plans").mkdir()
            (copy / "plans" / "plan_v2.md").write_text("bad\n")
            _git(copy, "add", "plans/plan_v2.md")
            self.assertNotEqual(_git(copy, "commit", "-m", "bad worktree").returncode, 0)
            scratch = root / "studio" / "scratch"
            scratch.mkdir(parents=True)
            old = scratch / "old.txt"
            fresh = scratch / "fresh.txt"
            old.write_text("old")
            fresh.write_text("fresh")
            moment = datetime.strptime("2026-12-18 02:00:00", "%Y-%m-%d %H:%M:%S")
            os.utime(old, ((moment - timedelta(days=8)).timestamp(),) * 2)
            os.utime(fresh, ((moment - timedelta(days=1)).timestamp(),) * 2)
            track = root / "track"
            track.mkdir()
            house(connect(track), root / "studio", track / "tracker.db", "2026-12-18 02:00:00", lambda path: path, lambda _line: None)
            self.assertFalse(old.exists())
            self.assertTrue(fresh.exists())
            self.assertEqual(sweep(scratch, "2026-12-18 02:00:00"), [])


if __name__ == "__main__":
    unittest.main()
