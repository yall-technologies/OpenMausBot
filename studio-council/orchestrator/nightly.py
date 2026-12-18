"""Night run: distillation pairs, a restorable backup, and the morning note."""

import argparse
import sys
from pathlib import Path

from orchestrator.db.unit import copy_db, open_db, ping_db
from orchestrator.distill_export import write_pairs


def run_night(db_path: Path, dest: Path, pairs: list[dict], forecast: str, actual: str) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    jsonl = dest / "pairs.jsonl"
    count = write_pairs(pairs, jsonl)
    backup = dest / "tracker.db"
    copy_db(db_path, backup)
    note = dest / "morning.txt"
    note.write_text(f"9.3 forecast {forecast} actual {actual}\n")
    restored = dest / "restored.db"
    copy_db(backup, restored)
    conn = open_db(restored)
    try:
        ping_db(conn)
    finally:
        conn.close()
    return {"pairs": count, "backup": str(backup), "note": note.read_text(), "restored": True}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="orchestrator.nightly")
    parser.add_argument("--db", required=True)
    parser.add_argument("--dest", required=True)
    parser.add_argument("--forecast", required=True)
    parser.add_argument("--actual", required=True)
    parser.add_argument("--pair", action="append", default=[])
    args = parser.parse_args(argv)
    pairs = []
    for item in args.pair:
        prompt, _sep, completion = item.partition("=")
        if not prompt or not completion:
            print("a pair is prompt=completion", file=sys.stderr)
            return 2
        pairs.append({"prompt": prompt, "completion": completion})
    if not pairs:
        print("a night needs a pair", file=sys.stderr)
        return 2
    result = run_night(Path(args.db), Path(args.dest), pairs, args.forecast, args.actual)
    sys.stdout.write(result["note"])
    return 0 if result["pairs"] >= 1 and result["restored"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
