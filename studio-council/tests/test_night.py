"""The night run: offline, thirteen packs, a caught canary, pause, and resume."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from council_stub import start
from plant_night import NOW, plant
from plants import connect
from orchestrator import canary
from orchestrator.night_turn import NightRefused, cloud_call, keep
from orchestrator.nightly import NightCrashed, guard, load_plan, run, window

ROOT = Path(__file__).resolve().parents[1]


def _words(path: Path) -> int:
    return len(path.read_text().split())


class NightTest(unittest.TestCase):
    def test_schedule_and_the_local_council(self):
        with self.assertRaises(NightRefused):
            window("2026-12-18 00:59:59")
        self.assertEqual(window("2026-12-18 01:00:00"), "run")
        self.assertEqual(window("2026-12-18 06:00:00"), "report")
        self.assertEqual(window("2026-12-18 06:30:00"), "report")
        with self.assertRaises(NightRefused):
            window("2026-12-18 06:30:01")
        config = json.loads((ROOT / "control" / "night_council.json").read_text())
        seats = {seat["model"]: seat["port"] for seat in config["lenses"]}
        seats[config["chairman"]["model"]] = config["chairman"]["port"]
        self.assertEqual(seats, {
            "gpt-oss-120b": 8002,
            "nemotron-3.5-super-120b": 8003,
            "mistral-medium-3.5": 8006,
            "qwen3-vl-235b": 8001,
        })
        models = list(seats)
        self.assertEqual(len(load_plan(models, 80000, {name: 10000 for name in models})), 1)
        one = load_plan(models, 8000, {name: 10000 for name in models})
        self.assertEqual(one, [[name] for name in models])

    def test_files_are_one_job(self):
        for name in ("canary.py", "day_pack.py", "nightly.py", "night_turn.py", "night_house.py"):
            text = (ROOT / "orchestrator" / name).read_text().splitlines()
            self.assertLessEqual(len(text), 300, name)
            self.assertTrue(text[0].startswith('"""One job:'), name)
        self.assertEqual(len(list((ROOT / "evals" / "canary").glob("*/case.json"))), 4)

    def test_a_proposal_without_evidence_is_dropped_and_three_is_the_cap(self):
        pack = "evidence:said5\nevidence:said1\n"
        reply = {
            "findings": ["slow"],
            "proposals": [
                {"change": "bare"},
                {"change": "foreign", "evidence_ids": ["missing"]},
                {"change": "a", "evidence_ids": ["said5"]},
                {"change": "b", "evidence_ids": ["said1"]},
                {"change": "c", "evidence_ids": ["said5"]},
                {"change": "d", "evidence_ids": ["said5"]},
            ],
        }
        kept = keep(reply, pack)
        self.assertEqual([item["change"] for item in kept["proposals"]], ["a", "b", "c"])
        self.assertGreaterEqual(kept["dropped"], 1)

    def test_no_request_leaves_and_the_canary_is_caught(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            planted = plant(directory)
            server = start(planted["reply"])
            self._point_council(planted["studio"], server.server_address[1])
            try:
                result = run(planted["conn"], planted["studio"], planted["db"], NOW)
            finally:
                server.shutdown()
            log = (planted["studio"] / "reports" / "night" / "2026-12-18" / "proxy.log").read_text()
            self.assertIn("refused cloud https://api.openai.com", log)
            self.assertNotIn("connect ", log)
            self.assertEqual(os.environ.get("STUDIO_OFFLINE"), "1")
            packs = list((planted["studio"] / "reports" / "night" / "2026-12-18").glob("*.md"))
            self.assertEqual(len(packs), 13)
            self.assertTrue(all(_words(path) <= 6000 for path in packs))
            self.assertTrue(result["canary"]["caught"])
            self.assertEqual(result["canary"]["tag"], "tool")
            page = Path(result["report"]).read_text()
            self.assertIn("canary caught", page)
            self.assertIn("13 MEMORY", page)
            self.assertIn("14 CONDUCT", page)
            self.assertIn("VERDICT: RED", page)
            self.assertIn("complaint", page)
            self.assertIn("doc_steward office", (planted["studio"] / "reports" / "night" / "2026-12-18" / "night.log").read_text())
            order = planted["conn"].execute("SELECT complaint_id FROM improvements ORDER BY rowid").fetchall()
            self.assertGreaterEqual(len(order), 1)
            self.assertEqual(order[0]["complaint_id"], "said5")
            self.assertTrue(all(row["complaint_id"] in ("said5", "said1") for row in order))
            night_log = (planted["studio"] / "reports" / "night" / "2026-12-18" / "night.log").read_text()
            self.assertIn("dropped ", night_log)
            turns = list((planted["studio"] / "reports" / "night" / "2026-12-18" / "turns").glob("*.json"))
            self.assertEqual(len(turns), 13)
            for path in turns:
                body = json.loads(path.read_text())
                self.assertLessEqual(len(body["proposals"]), 3)
                self.assertIn("findings", body)
            whole = json.loads((planted["studio"] / "reports" / "night" / "2026-12-18" / "whole.json").read_text())
            self.assertLessEqual(len(whole["proposals"]), 3)
            self.assertEqual(len(night_untagged(planted["conn"])), 0)
            house = (planted["studio"] / "reports" / "night" / "2026-12-18" / "night.log").read_text()
            for task in ("distill ", "memory", "recall_golden", "backup ", "push refused", "route_log", "idea_index 1"):
                self.assertIn(task, house)
            self.assertTrue((planted["studio"] / "reports" / "night" / "2026-12-18" / "tracker.backup").stat().st_size > 0)
            planted["conn"].close()

    def test_a_missed_canary_turns_the_report_red(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            case = studio / "evals" / "canary" / "broken-tool"
            case.mkdir(parents=True)
            (case / "case.json").write_text(json.dumps({
                "ref": "brokentool", "expect": "tool", "text": "the tool timed out", "signature": "",
                "skipped": False, "with_check": False, "rule": "none", "memory": False,
            }))
            conn = connect(directory)
            result = run(conn, studio, directory / "tracker.db", NOW, canary_name="broken-tool")
            self.assertFalse(result["canary"]["caught"])
            self.assertIn("RED", Path(result["report"]).read_text())
            conn.close()

    def test_each_shipped_canary_gets_its_tag(self):
        for name, expect in (
            ("broken-tool", "tool"),
            ("skipped-step", "process"),
            ("hidden-memory", "recall"),
            ("vague-brief", "prompt"),
        ):
            with tempfile.TemporaryDirectory() as raw:
                directory = Path(raw)
                conn = connect(directory)
                result = canary.run_case(conn, directory / "studio", NOW, name)
                self.assertEqual(result["tag"], expect, name)
                self.assertTrue(result["caught"], name)
                conn.close()

    def test_a_queued_build_pauses_and_resume_continues(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            planted = plant(directory, queued=True)
            paused = run(planted["conn"], planted["studio"], planted["db"], NOW)
            self.assertTrue(paused["paused"])
            self.assertEqual(paused["stage"], 4)
            log = (planted["studio"] / "reports" / "night" / "2026-12-18" / "night.log").read_text()
            self.assertIn("paused before model call", log)
            proxy = (planted["studio"] / "reports" / "night" / "2026-12-18" / "proxy.log").read_text()
            self.assertNotIn("local model unreachable", proxy)
            stage = planted["conn"].execute(
                "SELECT state FROM events WHERE kind = 'audit' AND step_seq = 4"
            ).fetchone()
            self.assertIsNone(stage)
            planted["conn"].execute("UPDATE events SET state = 'done' WHERE id = 'build1'")
            planted["conn"].commit()
            resumed = run(planted["conn"], planted["studio"], planted["db"], NOW)
            self.assertFalse(resumed["paused"])
            done = planted["conn"].execute(
                "SELECT state FROM events WHERE kind = 'audit' AND step_seq = 4"
            ).fetchone()
            self.assertEqual(done["state"], "done")
            planted["conn"].close()

    def test_a_crash_resumes_the_claimed_stage(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            planted = plant(directory)
            with self.assertRaises(NightCrashed):
                run(planted["conn"], planted["studio"], planted["db"], NOW, crash_after=2)
            first = planted["conn"].execute(
                "SELECT state, finished_at FROM events WHERE kind = 'audit' AND step_seq = 1"
            ).fetchone()
            claimed = planted["conn"].execute(
                "SELECT state FROM events WHERE kind = 'audit' AND step_seq = 2"
            ).fetchone()
            self.assertEqual(first["state"], "done")
            self.assertEqual(claimed["state"], "claimed")
            run(planted["conn"], planted["studio"], planted["db"], NOW)
            again = planted["conn"].execute(
                "SELECT state, finished_at FROM events WHERE kind = 'audit' AND step_seq = 1"
            ).fetchone()
            second = planted["conn"].execute(
                "SELECT state FROM events WHERE kind = 'audit' AND step_seq = 2"
            ).fetchone()
            self.assertEqual(again["finished_at"], first["finished_at"])
            self.assertEqual(second["state"], "done")
            planted["conn"].close()

    def test_writes_stay_inside_the_studio_and_a_product_push_is_refused(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            tracker = directory / "tracker.db"
            studio.mkdir()
            self.assertEqual(guard(studio / "reports" / "x.txt", studio, tracker), (studio / "reports" / "x.txt").resolve())
            with self.assertRaises(NightRefused):
                guard(Path("/tmp/outside.txt"), studio, tracker)
            with self.assertRaises(NightRefused):
                guard(studio / "HorseGPT" / "x", studio, tracker)
            bare = directory / "bare"
            subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
            subprocess.run(["git", "init", str(studio)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(studio), "config", "user.email", "studio@example.com"], check=True)
            subprocess.run(["git", "-C", str(studio), "config", "user.name", "Studio"], check=True)
            (studio / "readme.txt").write_text("night\n")
            subprocess.run(["git", "-C", str(studio), "add", "readme.txt"], check=True)
            subprocess.run(["git", "-C", str(studio), "commit", "-m", "night"], check=True, capture_output=True)
            lines = []
            from orchestrator.night_house import push_local
            subprocess.run(["git", "-C", str(studio), "remote", "add", "origin", "https://github.com/example/product.git"], check=True)
            push_local(studio, lines.append)
            self.assertIn("push refused: product remote", lines)
            subprocess.run(["git", "-C", str(studio), "remote", "set-url", "origin", str(bare)], check=True)
            push_local(studio, lines.append)
            self.assertTrue(any(line.startswith("pushed ") for line in lines))
            local = subprocess.run(["git", "-C", str(studio), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
            remote = subprocess.run(["git", "-C", str(bare), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
            self.assertEqual(local.stdout, remote.stdout)

    def test_the_hard_stop_writes_the_report_and_runs_no_stage(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            studio.mkdir()
            conn = connect(directory)
            stopped = run(conn, studio, directory / "tracker.db", "2026-12-18 06:00:00")
            self.assertTrue(stopped["stopped"])
            self.assertTrue(Path(stopped["report"]).is_file())
            stages = conn.execute("SELECT COUNT(*) FROM events WHERE kind = 'audit'").fetchone()[0]
            self.assertEqual(stages, 0)
            with self.assertRaises(NightRefused):
                run(conn, studio, directory / "tracker.db", "2026-12-18 00:30:00")
            conn.close()

    def test_bin_night_on_the_fixture(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            planted = plant(directory)
            planted["conn"].close()
            server = start(planted["reply"])
            self._point_council(planted["studio"], server.server_address[1])
            try:
                completed = subprocess.run(
                    ["python3", str(ROOT / "bin" / "night"), "--db", str(planted["db"]),
                     "--root", str(planted["studio"]), "--now", NOW],
                    capture_output=True, text=True, check=False,
                )
            finally:
                server.shutdown()
            self.assertEqual(completed.returncode, 0, completed.stderr)
            log = (planted["studio"] / "reports" / "night" / "2026-12-18" / "proxy.log").read_text()
            self.assertIn("refused cloud", log)
            self.assertNotIn("connect ", log)

    def _point_council(self, studio: Path, port: int) -> None:
        config = json.loads((ROOT / "control" / "night_council.json").read_text())
        for seat in config["lenses"]:
            seat["port"] = port
        config["chairman"]["port"] = port
        path = studio / "control" / "night_council.json"
        path.write_text(json.dumps(config))


def night_untagged(conn) -> list:
    from orchestrator.db import night_io
    return night_io.untagged(conn)


if __name__ == "__main__":
    unittest.main()
