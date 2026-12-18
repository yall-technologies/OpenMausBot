"""Command line for the studio service."""

import argparse
from pathlib import Path

from orchestrator.server import make_server
from orchestrator.studio import ROOT, Studio


def _studio(args) -> Studio:
    root = Path(args.root)
    return Studio.open(
        Path(args.db),
        Path(args.horse),
        Path(args.worktrees),
        Path(args.loops),
        Path(args.profile),
        Path(args.context),
        Path(args.terms),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="studio")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--db", required=True)
    parser.add_argument("--horse", required=True)
    parser.add_argument("--worktrees", required=True)
    parser.add_argument("--loops", default=str(ROOT / "control" / "loops.json"))
    parser.add_argument("--profile", default=str(ROOT / "memory" / "owner" / "profile.md"))
    parser.add_argument("--context", required=True)
    parser.add_argument("--terms", default=str(ROOT / "control" / "owner_terms.json"))
    sub = parser.add_subparsers(dest="cmd", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8811)
    copy = sub.add_parser("context-copy")
    copy.add_argument("--dest", required=True)
    release = sub.add_parser("release")
    release.add_argument("--health", required=True)
    release.add_argument("--family", required=True)
    release.add_argument("--small", required=True)
    release.add_argument("--everyone", required=True)
    release.add_argument("--at", required=True)
    claim = sub.add_parser("claim-lane")
    claim.add_argument("--slug", required=True)
    claim.add_argument("--at", required=True)
    args = parser.parse_args(argv)
    if args.cmd == "serve":
        studio = _studio(args)
        server = make_server(studio, args.host, args.port)
        server.serve_forever()
        return 0
    studio = _studio(args)
    if args.cmd == "context-copy":
        studio.copy_context(Path(args.dest))
        return 0
    if args.cmd == "release":
        result = studio.release(
            {"family": args.family, "small": args.small, "everyone": args.everyone},
            args.health, args.at,
        )
        print(result["final"], result["commit_sha"], result["probe_exit"])
        return 0 if result["final"] == "everyone" else 10
    if args.cmd == "claim-lane":
        try:
            row = studio.claim_lane(args.slug, args.at)
        except ValueError as exc:
            print(exc)
            return 1
        print(row["slug"], row["lane"])
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
