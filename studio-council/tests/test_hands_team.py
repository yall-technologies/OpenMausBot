import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from orchestrator.hands_gate import (
    after_apply, call_model, compile_brief, hands_engine, instances, jail_env, load_config,
    night_secret, release_customer, reserve_slots, routine_state, run_token, sign_design,
)
from orchestrator.route_rules import hands_candidates
from orchestrator.team_shape import parse_team
from orchestrator.transport import (
    apply_argv, continue_argv, doctor_argv, events_argv, interrupt_argv, pause_argv,
    resume_argv, run_argv, status_argv,
)

ROOT = Path(__file__).resolve().parents[1]
COUNCILS = (
    "ceo", "office", "product", "design", "architect", "engineering", "qa-release",
    "ai-council", "growth", "money", "legal-safety", "ops-support", "inspector",
)
PHRASE = "you type what the work order says; you do not decide scope"


def _calls(root: Path) -> list[str]:
    hits = []
    for path in root.rglob("*"):
        if not path.is_file() or path.name == "omb" or "docs" in path.parts or "tests" in path.parts or path.suffix not in {".py", ".sh", ""}:
            continue
        if path.suffix == "" and path.parent.name != "bin":
            continue
        text = path.read_text(errors="ignore")
        if "pnpm omb" in text or "openmausbot" in text or ":8800" in text or "Acts as me" in text:
            hits.append(str(path.relative_to(root)))
    return hits


class HandsTeamTest(unittest.TestCase):
    def test_team_file_verbs_and_the_jail_switch(self):
        team = parse_team((ROOT / "control" / "studio-team.yaml").read_text())
        bots = {bot["name"]: bot for bot in team["bots"]}
        self.assertEqual(len(bots), 16)
        for name in COUNCILS:
            bot = bots[name]
            self.assertEqual(bot["model"], f"studio-council/council-{name}")
            self.assertEqual(bot["approval"], "ask")
            self.assertEqual(bot["computer"], "off")
            self.assertIsNone(bot.get("cwd"))
            self.assertEqual(bool(bot.get("chief")), name == "ceo")
        work = "/Users/andysuperstudio/Desktop/AI/06_Projects/_worktrees"
        self.assertEqual(bots["eng-exec"]["model"], "studio-hands/opencode")
        self.assertEqual(bots["qa-exec"]["model"], "studio-audit/opencode")
        self.assertEqual(bots["ops-exec"]["model"], "studio-audit/opencode")
        for name in ("eng-exec", "qa-exec", "ops-exec"):
            self.assertEqual(bots[name]["approval"], "full")
            self.assertEqual(bots[name]["computer"], "local")
            self.assertEqual(bots[name]["cwd"], work)
        self.assertEqual(hands_engine("ops-exec", False), "studio-audit")
        self.assertEqual(hands_engine("ops-exec", True), "studio-hands")
        self.assertEqual(hands_engine("eng-exec", False), "studio-hands")
        self.assertEqual(team["rooms"][0]["responder"], "ceo")
        self.assertIn("Builds do not run", team["rooms"][0]["brief"])
        routine = team["routines"][0]
        self.assertEqual(routine_state(routine["enabled"]), "paused")
        self.assertEqual(after_apply(routine["name"]), ["PATCH", "/api/routines/Weekly team check"])
        souls = list((ROOT / "control" / "souls").glob("*.md"))
        self.assertEqual(len(souls), 16)
        self.assertTrue(all(path.stat().st_size < 23500 for path in souls))
        for name in ("eng-exec", "qa-exec", "ops-exec"):
            self.assertIn(PHRASE, (ROOT / "control" / "souls" / f"{name}.md").read_text())
        qa = (ROOT / "control" / "souls" / "qa-release.md").read_text()
        ops = (ROOT / "control" / "souls" / "ops-support.md").read_text()
        self.assertIn("quality and reliability", qa)
        self.assertIn("customer desk", ops)
        self.assertIn("keys", ops)
        brief = compile_brief("Playbook: name the proof.", "Goal: ship the gate.")
        self.assertIn("Playbook: name the proof.", brief)
        signed = sign_design(["shots/home.png"])
        self.assertEqual(signed["shots"], ["shots/home.png"])
        with self.assertRaises(ValueError):
            sign_design([])
        config = load_config()
        self.assertEqual(config["rooms"]["turnTimeoutMinutes"], 10)
        found = instances()
        self.assertEqual(found["studio-council"]["config"]["tools"], False)
        self.assertEqual(found["studio-hands"]["config"]["cli"], "jail_exec.sh engineering opencode acp")
        self.assertEqual(found["studio-audit"]["config"]["cli"], "jail_exec.sh auditor opencode acp")
        self.assertEqual(_calls(ROOT), [])
        program = ROOT / "bin" / "omb"
        event = {"id": "e1", "workspace": "app", "milestone": "m", "kind": "turn"}
        run = run_argv(program, "ceo", "msg.txt", event)
        self.assertEqual(run[1:8], ["run", "ceo", "--message-file", "msg.txt", "--task", "new", "--title"])
        self.assertIn("--send-id", run)
        self.assertIn("--timeout", run)
        self.assertIn("45m", run)
        self.assertEqual(continue_argv(program, "ceo", "msg.txt", "thread-1")[-2:], ["--task", "thread-1"])
        self.assertEqual(events_argv(program)[1:], ["events", "--kind", "message"])
        self.assertEqual(pause_argv(program)[1:], ["bots", "pause", "--all"])
        self.assertEqual(resume_argv(program)[1:], ["bots", "resume", "--all"])
        self.assertEqual(interrupt_argv(program, "thread-9")[1:], ["interrupt", "--thread", "thread-9", "--tree"])
        self.assertEqual(apply_argv(program, "control/studio-team.yaml", check=True)[-2:], ["control/studio-team.yaml", "--check"])
        self.assertEqual(doctor_argv(program)[1:], ["doctor", "--json"])
        self.assertEqual(status_argv(program)[1:], ["status", "--json"])
        cloud = {"deepseek-v4.1-flash:1214", "kimi-k3.1-pro", "minimax-m3.1-flash", "glm-5.4"}
        self.assertNotIn("kimi-k3.1-pro", hands_candidates("engineering", cloud))
        with self.assertRaises(PermissionError):
            call_model(None)
        self.assertEqual(reserve_slots(False, 2), 2)
        self.assertEqual(reserve_slots(True, 2), 0)
        self.assertEqual(run_token(False), "run-token")
        with self.assertRaises(PermissionError):
            run_token(True)
        with self.assertRaises(PermissionError):
            jail_env({"STUDIO_PROXY_KEY": "hidden"})
        with self.assertRaises(PermissionError):
            release_customer("this is customer data", set())
        release_customer("this is customer data", {48})
        self.assertEqual(night_secret(lambda _path: True), {"chat": "refused", "hands": "refused", "run token": "refused"})
        with tempfile.TemporaryDirectory() as raw:
            dest = Path(raw) / "config.json"
            dest.write_text("{}\n")
            completed = subprocess.run(
                [str(ROOT / "bin" / "setup_hands.sh"), str(dest)],
                env={**os.environ, "STUDIO_PROXY_KEY": "plain-test-value"},
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(completed.stdout, "")
            self.assertNotIn("plain-test-value", completed.stderr)
            body = json.loads(dest.read_text())
            self.assertEqual(body["instances"]["studio-hands"]["environment"]["STUDIO_PROXY_KEY"], "plain-test-value")
            self.assertEqual(stat.S_IMODE(dest.stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
