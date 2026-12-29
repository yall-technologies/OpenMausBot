#!/usr/bin/env python3
"""Council proxy on 127.0.0.1:8010. One OpenMausBot call, four seat keys."""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from orchestrator.cloud_seats import SHARED_KEY_SWITCH, secret_values
from orchestrator.db.connect import connect
from orchestrator.db.council_turn_io import abandon_running
from orchestrator.proxy_server import make_server
from orchestrator.studio_home import load_env, migrate, stamp
from orchestrator.turn_log import TurnLog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="council_proxy")
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--db", type=Path)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--no-migrate", action="store_true")
    parser.add_argument("--shared-ollama-key", action="store_true")
    args = parser.parse_args(argv)
    load_env()
    env = dict(os.environ)
    if args.shared_ollama_key:
        env[SHARED_KEY_SWITCH] = "1"
    if args.db:
        if not args.no_migrate:
            migrate(args.db)
        conn = connect(args.db)
        abandon_running(conn, stamp())
        conn.close()
    log = TurnLog(args.db, args.log, [value for value in secret_values(env) if len(value) >= 8])
    slots = int(env.get("STUDIO_PLAN_SLOTS") or 3)
    server = make_server(env, log, port=args.port, slots=slots)
    log.line(event="proxy.listening", port=server.server_address[1])
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
