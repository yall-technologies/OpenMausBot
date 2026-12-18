"""The daily page matches its views, and a bad sentence is refused."""

import json
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from reports.daily import NUMBERS, DailyRefused, check_sentences, gated, write
from orchestrator.db.ids import new_id
from orchestrator.db.root_cause_io import insert_cause
from orchestrator.escalation_packet import packet
from ui.mission_control import press_audit, render

ROOT = Path(__file__).resolve().parents[1]


def _cause(conn, tag: str, role: str, when: str) -> None:
    insert_cause(
        conn, kind="audit", failure_ref=new_id(), workspace=None, role=role, tag=tag,
        method="rule", evidence={"replay_ids": [], "changed": tag, "before": tag, "after": tag}, now=when,
    )


class DailyTest(unittest.TestCase):
    def test_the_page_matches_the_views_and_rejects_a_wrong_number(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            studio.mkdir()
            conn = connect(directory)
            conn.execute(
                "INSERT INTO complaints (id, first_message_id, words, times_said, last_said_at)"
                " VALUES ('said1', 'm1', 'once', 1, ?)",
                (NOW,),
            )
            page = write(conn, studio, "2026-12-18 01:00:00", {"caught": True, "tag": "tool", "expect": "tool"})
            text = page.read_text()
            count = conn.execute("SELECT COUNT(*) FROM v_open_complaints").fetchone()[0]
            self.assertIn(f"open {count}", text)
            self.assertIn("VERDICT: GREEN", text)
            self.assertIn("FORECAST not yet measured", text)
            self.assertIn("BACKUP last restore drill", text)
            for section in (
                "STUDIO HEALTH", "Limiting factor:", "In plain words:", "RED OR STOPPED:",
                "1 FOLLOWING THE STEPS", "2 GETTING IT RIGHT", "3 RECALL", "4 WHAT BROKE AND WHY",
                "5 WHAT IT FIXED ITSELF", "6 THINGS YOU SAID TWICE", "7 TRACKERS AWAKE",
                "8 NEEDS A RE-AUDIT", "9 NEEDS YOU", "10 LOOPS", "11 STRAIGHT ANSWERS",
                "12 ROUTING", "13 MEMORY", "14 CONDUCT", "15 ASKS",
            ):
                self.assertIn(section, text)
            self.assertLessEqual(len(text.splitlines()), 57)
            data = json.loads(page.with_suffix(".json").read_text())
            self.assertEqual(data["complaints"], str(count))
            self.assertEqual(data["definitions"]["complaints"]["source"], "v_open_complaints")
            self.assertEqual(data["unknown"]["tone"], "grey")
            self.assertIn("UNKNOWN", text)
            blank = dict(NUMBERS["complaints"])
            blank["owner"] = ""
            self.assertIsNone(gated(blank, 4))
            with self.assertRaises(DailyRefused):
                check_sentences(text, ["The score is 9999."])
            html = render(studio, NOW, conn)
            self.assertEqual(conn.total_changes, conn.total_changes)
            before = conn.total_changes
            render(studio, NOW, conn)
            self.assertEqual(conn.total_changes, before)
            for key, value in data["nine"].items():
                self.assertIn(str(value), html)
            from orchestrator.db.insert_workspace import insert_workspace
            insert_workspace(conn, "alphaone", "Alpha", "one", str(studio / "alphaone"), "branch-alpha", NOW)
            insert_workspace(conn, "betatwo", "Beta", "two", str(studio / "betatwo"), "branch-beta", NOW)
            html = render(studio, "2026-12-18 01:00:00", conn)
            self.assertIn('data-audit="everything"', html)
            self.assertIn('data-audit="alphaone"', html)
            self.assertIn('data-audit="betatwo"', html)
            press_audit(conn, "studiohello", NOW)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM audits WHERE trigger = 'button'").fetchone()[0], 1)
            body = packet("the gate is done", "the test failed", "the office council")
            self.assertIn("claimed done vs proof:", body)
            self.assertIn("who else breaks:", body)
            conn.close()

    def test_a_missed_canary_is_red_and_a_handled_trigger_is_yellow(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            studio.mkdir()
            conn = connect(directory)
            missed = write(conn, studio, NOW, {"caught": False, "tag": "gap", "expect": "tool"})
            self.assertIn("VERDICT: RED", missed.read_text())
            self.assertIn("canary miss", missed.read_text())
            conn.execute(
                "INSERT INTO audits (id, workspace, started_by, trigger, state, started_at)"
                " VALUES ('handled', NULL, 'report', 'complaint', 'resumed', ?)",
                (NOW,),
            )
            conn.execute(
                "INSERT INTO complaints (id, first_message_id, words, times_said, last_said_at)"
                " VALUES ('said3', 'm3', 'again', 3, ?)",
                (NOW,),
            )
            yellow = write(conn, studio, "2026-12-19 01:00:00", {"caught": True, "tag": "tool", "expect": "tool"})
            self.assertIn("VERDICT: YELLOW", yellow.read_text())
            self.assertIn("8 NEEDS A RE-AUDIT complaint", yellow.read_text())
            conn.close()

    def test_each_re_audit_trigger_starts_an_audit(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            (studio / "control" / "prompts").mkdir(parents=True)
            conn = connect(directory)
            from orchestrator.db.insert_workspace import insert_workspace
            insert_workspace(conn, "stepws", "Steps", "steps", str(studio / "stepws"), "branch-step", NOW)
            for day, index in (("2026-12-17", 0), ("2026-12-18", 1)):
                conn.execute(
                    "INSERT INTO step_runs (id, workspace, item_id, step, status, started_at)"
                    " VALUES (?, 'stepws', 'item', 6, 'skipped', ?)",
                    (f"step{index}", f"{day} 01:00:00"),
                )
            for index in (1, 2):
                conn.execute("INSERT INTO inbox_raw (message_id, text, created_at) VALUES (?, 'wrong', ?)", (f"m{index}", NOW))
                conn.execute(
                    "INSERT INTO owner_verdicts (id, message_id, target_kind, target_id, verdict, source, words, created_at)"
                    " VALUES (?, ?, 'item', 'item', 'wrong', 'one_word', 'wrong', ?)",
                    (f"v{index}", f"m{index}", f"2026-12-18 0{index}:00:00"),
                )
            conn.execute(
                "INSERT INTO events (id, workspace, kind, created_at) VALUES ('ev1', 'stepws', 'gate', ?)",
                (NOW,),
            )
            for index in range(3):
                conn.execute(
                    "INSERT INTO recall_log (id, event_id, query, returned_ids, outcome, judged_at)"
                    " VALUES (?, 'ev1', 'q', '[]', 'miss', ?)",
                    (f"rec{index}", NOW),
                )
            for index in range(3):
                _cause(conn, "tool", "engineering", NOW)
            for index in range(2):
                _cause(conn, "unknown", "engineering", NOW)
            conn.execute(
                "INSERT INTO eval_cases (id, born_from, role, file, sha256, held_out, created_at)"
                " VALUES ('case1', 'born', 'engineering', 'case1.yaml', 'abc', 0, ?)",
                (NOW,),
            )
            cause = conn.execute("SELECT id FROM root_causes LIMIT 1").fetchone()[0]
            for index in range(2):
                conn.execute(
                    "INSERT INTO improvements (id, root_cause_id, kind, target_path, diff_path, case_id, proposer, status)"
                    " VALUES (?, ?, 'tool', 'control/prompts/gate.txt', 'control/diffs/a.diff', 'case1', 'engineering', 'reverted')",
                    (f"imp{index}", cause),
                )
            for index, passed in ((0, 8), (1, 4)):
                conn.execute(
                    "INSERT INTO eval_runs (id, suite, git_sha, passed, total, output_path, created_at)"
                    " VALUES (?, 'full', 'abc', ?, 10, 'out', ?)",
                    (f"run{index}", passed, f"2026-12-1{index} 01:00:00"),
                )
            conn.execute(
                "INSERT INTO complaints (id, first_message_id, words, times_said, last_said_at)"
                " VALUES ('loud', 'm1', 'again', 3, ?)",
                (NOW,),
            )
            from orchestrator.db.mining_io import insert_turn
            insert_turn(conn, {"id": "q1", "speaker": "owner", "text": "is the gate done?", "said_at": NOW})
            insert_turn(conn, {"id": "q2", "speaker": "owner", "text": "is the gate done?", "said_at": "2026-12-18 02:00:00"})
            for index in range(10):
                insert_turn(conn, {"id": f"bot{index}", "speaker": "engineering", "text": "reply", "said_at": NOW})
            conn.execute(
                "INSERT INTO conduct_events (id, e_code, bot, job, what_next) VALUES ('bluff1', 'E-5', 'engineering', 'reply', 'checked')"
            )
            conn.execute("INSERT INTO loops (id, state) VALUES ('redloop', 'broken')")
            page = write(conn, studio, NOW, {"caught": True, "tag": "tool", "expect": "tool"})
            text = page.read_text()
            for name in (
                "step compliance", "owner right rate", "recall hit rate", "one cause repeating",
                "cause not found", "a fix that will not hold", "regression set", "complaint", "straight answers",
            ):
                self.assertIn(name, text)
                self.assertIsNotNone(conn.execute("SELECT id FROM audits WHERE trigger = ?", (name,)).fetchone())
            self.assertLess(text.index("RED OR STOPPED"), text.index("1 FOLLOWING"))
            self.assertIn("redloop", text)
            self.assertIn("bluffs 1", text)
            self.assertIn("repeated 1", text)
            self.assertIn("VERDICT: RED", text)
            conn.close()

    def test_three_days_of_one_limit_force_a_plan_b(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            folder = studio / "reports" / "daily"
            folder.mkdir(parents=True)
            for day in ("2026-12-16", "2026-12-17"):
                (folder / f"{day}.json").write_text(json.dumps({"date": day, "limiting": "loud"}) + "\n")
            conn = connect(directory)
            conn.execute(
                "INSERT INTO complaints (id, first_message_id, words, times_said, last_said_at)"
                " VALUES ('loud', 'm1', 'again', 3, ?)",
                (NOW,),
            )
            write(conn, studio, NOW, {"caught": True, "tag": "tool", "expect": "tool"})
            proposal = json.loads((studio / "control" / "proposals" / "plan-b.json").read_text())
            self.assertEqual(proposal["action"], "Plan B or scope cut")
            self.assertEqual(proposal["limiting"], "loud")
            conn.close()

    def test_no_report_at_seven_and_monday_lines(self):
        with tempfile.TemporaryDirectory() as raw:
            studio = Path(raw) / "studio"
            studio.mkdir()
            self.assertIn("NO REPORT", render(studio, "2026-12-18 07:00:00"))
            self.assertIn("color:red", render(studio, "2026-12-18 07:00:00"))
            conn = connect(Path(raw))
            conn.execute("UPDATE system_controls SET value = '2' WHERE key = 'stage'")
            page = write(conn, studio, "2026-12-21 01:00:00", {"caught": True, "tag": "tool", "expect": "tool"})
            text = page.read_text()
            self.assertIn("WHAT CHANGED IN ME THIS WEEK", text)
            self.assertIn("council engineering GREEN", text)
            self.assertGreaterEqual(text.count("week "), 5)
            conn.close()


if __name__ == "__main__":
    unittest.main()
