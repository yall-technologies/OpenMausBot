import subprocess
import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.hands_gate import instances, load_config
from orchestrator.loop_guard import enabled
from orchestrator.proof_check import tick
from orchestrator.shipped import (
    after_apply, build_timeout, chat_port, check_back, conduct_prefix, events_not_webhook,
    export_job, inspector_review, instructions, keep_offline, key_home, owned, parallelism,
    show_card, skill_changed, skill_in_brief, unused, uses_shipped,
)
from orchestrator.team_shape import parse_team
from orchestrator.upstream_canary import upgrade, way_back
from tests.contract.test_omb_cli import OmbCliTest

ROOT = Path(__file__).resolve().parents[1]


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def _repo(path: Path) -> None:
    path.mkdir()
    _git(path, "init", "-b", "main")
    _git(path, "config", "user.email", "studio@example.com")
    _git(path, "config", "user.name", "Studio")
    (path / "readme.txt").write_text("live\n")
    (path / "package.json").write_text('{"private": true}\n')
    _git(path, "add", "readme.txt", "package.json")
    _git(path, "commit", "-m", "live")


class ShippedTest(unittest.TestCase):
    def test_the_contract_file_is_the_verb_check(self):
        OmbCliTest("test_verbs_match_the_shipped_command_line").test_verbs_match_the_shipped_command_line()

    def test_shipped_uses_and_the_daemon_keeps_its_jobs(self):
        self.assertEqual(set(instances()), {"studio-council", "studio-hands", "studio-audit"})
        self.assertEqual(load_config()["rooms"]["turnTimeoutMinutes"], 10)
        self.assertEqual(chat_port(), 8799)
        self.assertFalse(uses_shipped("chat")["patch"])
        self.assertEqual(uses_shipped("customAcp")["driver"], "customAcp")
        self.assertIn("--send-id", uses_shipped("send-id")["flag"])
        self.assertEqual(events_not_webhook(), ["events", "--kind", "message"])
        self.assertEqual(build_timeout(), "45m")
        self.assertFalse(any(unused().values()))
        team = parse_team((ROOT / "control" / "studio-team.yaml").read_text())
        self.assertTrue(all(bot.get("approval") for bot in team["bots"]))
        self.assertTrue(all("allow" in bot["tools"] and "deny" in bot["tools"] for bot in team["bots"]))
        self.assertTrue(all(skill["enabled"] for bot in team["bots"] for skill in bot["skills"]))
        self.assertNotIn("studio-andy", {bot["name"] for bot in team["bots"]})
        self.assertEqual(team["bots"][-2]["model"].split("/")[0], "studio-audit")
        self.assertEqual(team["bots"][-1]["model"].split("/")[0], "studio-audit")
        self.assertTrue(enabled("eng-exec", daemon_started=True))
        self.assertEqual(parallelism(), 3)
        self.assertEqual(key_home(), "config.json")
        self.assertEqual(after_apply("weekly")[0], "PATCH")
        self.assertIn("One living document", conduct_prefix())
        text = instructions("The ceo council lists seat 1.")
        self.assertTrue(text.startswith("One living document"))
        self.assertTrue(text.endswith("seat 1."))
        seen = {"n": 0}

        def writer():
            seen["n"] += 1
            return "the proof"

        self.assertEqual(inspector_review(writer, lambda _text: "pass" if seen["n"] == 2 else "fail"), "the proof")
        self.assertLessEqual(seen["n"], 3)
        self.assertIsNone(check_back("ops-support", "2026-12-18T09:00:00")["routine"])
        held = keep_offline(["signup"], False)
        self.assertEqual(held["kept"], ["signup"])
        self.assertFalse(held["delivered"])
        self.assertEqual(show_card(True)["deploy"], "github-merge")
        with self.assertRaises(PermissionError):
            show_card(False)
        self.assertIn("Name the proof.", skill_in_brief("Name the proof.", "Ship the gate."))
        self.assertTrue(skill_changed("skills/playbook_import.md")["reapply"])
        for name in ("item-state", "tracker", "proof", "escalation", "routes", "loops"):
            self.assertIn("/orchestrator/", str(owned(name)))
        tick("proof-1")
        with self.assertRaises(ValueError):
            tick(None)
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            insert_workspace(conn, "app1", "App", "One", "/tmp/app1", "app/app1", "2026-12-18T00:00:00Z")
            self.assertEqual(conn.execute("SELECT state FROM workspaces WHERE slug = 'app1'").fetchone()[0], "Not started")
            self.assertGreater(conn.execute("SELECT COUNT(*) FROM routes").fetchone()[0], 0)
            self.assertTrue((ROOT / "ui" / "mission_control.py").is_file())
            conn.close()
            bundle = export_job(Path(raw) / "proof", "tree", "turns", {"note.txt": "shipped"})
            self.assertTrue((bundle / "tree" / "tree.txt").is_file())
            self.assertTrue((bundle / "transcripts" / "turns.txt").is_file())
            self.assertTrue((bundle / "files" / "note.txt").is_file())

    def test_the_weekly_upgrade_uses_a_spare_copy(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            live = root / "live"
            _repo(live)
            bare = root / "upstream.git"
            _git(root, "init", "--bare", str(bare))
            _git(live, "remote", "add", "upstream", str(bare))
            _git(live, "push", "upstream", "HEAD:main")
            _git(live, "checkout", "-b", "next")
            (live / "readme.txt").write_text("upstream\n")
            _git(live, "commit", "-am", "upstream")
            _git(live, "checkout", "main")
            red = upgrade(live, "next", "2026-12-18", lambda _copy: False)
            self.assertFalse(red["merged"])
            self.assertEqual((live / "readme.txt").read_text(), "live\n")
            moved = upgrade(live, "next", "2026-12-19", lambda _copy: True)
            self.assertTrue(moved["merged"])
            self.assertEqual((live / "readme.txt").read_text(), "upstream\n")
            way_back(live, moved["tag"])
            self.assertEqual((live / "readme.txt").read_text(), "live\n")


if __name__ == "__main__":
    unittest.main()
