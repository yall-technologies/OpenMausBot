"""Command line for the studio service."""

import argparse
import json
from pathlib import Path

from orchestrator.http_api import serve


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="studio")
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--work", type=Path, default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    serve_cmd = sub.add_parser("serve")
    serve_cmd.add_argument("--port", type=int, default=8812)

    brief = sub.add_parser("brief")
    brief.add_argument("spec", type=Path)

    brake = sub.add_parser("brake")
    brake.add_argument("--milestone", required=True)
    brake.add_argument("--workspace", required=True)
    brake.add_argument("--signature", required=True)
    brake.add_argument("--plan-b", action="store_true")

    sub.add_parser("pause")

    args = parser.parse_args(argv)
    work = (args.work or args.db.parent).resolve()
    if args.command == "serve":
        httpd = serve(args.db, work, port=args.port)
        print(f"studio listening on http://127.0.0.1:{httpd.server_address[1]}")
        httpd.serve_forever()
        return 0
    httpd = serve(args.db, work, port=0)
    try:
        return _run(httpd, args)
    finally:
        httpd.server_close()
        httpd.app["conn"].close()


def _run(httpd, args) -> int:
    from orchestrator.serve_brakes import apply_brake, set_pause
    from orchestrator.serve_briefs import compile_many

    conn = httpd.app["conn"]
    work = httpd.app["work_root"]
    if args.command == "brief":
        payload = json.loads(args.spec.read_text())
        print(json.dumps(compile_many(conn, work, payload)))
        return 0
    if args.command == "brake":
        print(json.dumps(apply_brake(conn, {
            "milestone": args.milestone,
            "workspace": args.workspace,
            "signature": args.signature,
            "has_plan_b": args.plan_b,
        })))
        return 0
    if args.command == "pause":
        print(json.dumps(set_pause(conn, True)))
        return 0
    return 2


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
