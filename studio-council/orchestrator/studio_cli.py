"""The studio command line."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from orchestrator import engine_setup, supervisor
from orchestrator.bot_route import COUNCILS
from orchestrator.cloud_seats import SHARED_KEY_SWITCH
from orchestrator.db.connect import connect
from orchestrator.hands_gate import load_config
from orchestrator.intake import outcome, queue_intake
from orchestrator.paths import ROOT
from orchestrator.studio_home import home, load_env, migrate, proxy_key, tracker
from orchestrator.transport import apply_argv


def _parser() -> argparse.ArgumentParser:
    ports = load_config()["studio"]
    parser = argparse.ArgumentParser(prog="studio")
    parser.add_argument("--home", help="data folder (default ~/.studio-council)")
    parser.add_argument("--omb", type=Path, default=ROOT / "bin" / "omb")
    parser.add_argument("--omb-dir", type=Path, default=Path(os.environ.get("OMB_DIR") or ROOT.parent))
    parser.add_argument("--omb-port", type=int)
    parser.add_argument("--proxy-port", type=int, default=ports["proxy_port"])
    parser.add_argument("--mission-port", type=int, default=ports["mission_port"])
    sub = parser.add_subparsers(dest="command", required=True)
    start = sub.add_parser("start", help="run the proxy, the daemon and Mission Control")
    start.add_argument("--shared-ollama-key", action="store_true")
    setup = sub.add_parser("setup", help="add the council engine to MausBot's config")
    setup.add_argument("--config", type=Path)
    team = sub.add_parser("team", help="apply the thirteen council bots to MausBot")
    team.add_argument("--dry-run", action="store_true")
    ask = sub.add_parser("ask", help="queue a message for a council")
    ask.add_argument("bot", choices=COUNCILS)
    ask.add_argument("text")
    ask.add_argument("--wait", type=float, default=0)
    sub.add_parser("status", help="report whether the services answer")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    load_env()
    folder = home(args.home)
    omb = args.omb.resolve()
    omb_dir = args.omb_dir.expanduser().resolve()
    env = supervisor.omb_env(args.omb_port, omb_dir)
    if args.command == "start":
        if args.shared_ollama_key:
            env[SHARED_KEY_SWITCH] = "1"
        return supervisor.run(folder, omb, args.proxy_port, args.mission_port, env)
    if args.command == "setup":
        config = (args.config or engine_setup.default_config_path()).expanduser()
        backup = engine_setup.install_engine(config, proxy_key(folder), args.proxy_port, omb_dir)
        print(f"added {engine_setup.ENGINE} to {config}" + (f" (backup {backup})" if backup else ""))
        print("restart MausBot, then run: studio team")
        return 0
    if args.command == "team":
        command = apply_argv(omb, str(engine_setup.write_team(folder)))
        if args.dry_run:
            command.append("--dry-run")
        return subprocess.run(command, env=supervisor.child_env(env, "team"), check=False).returncode
    if args.command == "status":
        report = {"proxy": supervisor.probe(args.proxy_port), "mission": supervisor.probe(args.mission_port),
                  "mausbot": supervisor.mausbot_status(omb, supervisor.child_env(env, "status"))}
        for name, state in report.items():
            print(supervisor.describe(name, state))
        return 0 if all(state.get("ok") for state in report.values()) else 1
    return _ask(folder, args.bot, args.text, args.wait)


def _ask(folder: Path, bot: str, text: str, wait: float) -> int:
    db = tracker(folder)
    if not db.is_file():
        migrate(db)
    conn = connect(db)
    try:
        try:
            event_id = queue_intake(conn, bot, text)
        except ValueError as exc:
            print(exc, file=sys.stderr)
            return 2
        deadline = time.monotonic() + wait
        result = outcome(conn, event_id)
        while wait and result["state"] in ("queued", "claimed") and time.monotonic() < deadline:
            time.sleep(0.5)
            result = outcome(conn, event_id)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if result["state"] == "failed" or (wait and result["state"] != "done"):
            return 1
        return 0
    finally:
        conn.close()
