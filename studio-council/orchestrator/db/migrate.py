"""One job: apply and undo the studio SQL migrations on a connection."""

import argparse
import sqlite3
import sys
from pathlib import Path

from orchestrator.db.unit import checkpoint, open_db


def migration_files(folder: Path) -> list[Path]:
    return sorted(
        path for path in folder.glob("[0-9]*.sql") if not path.name.endswith(".down.sql")
    )


def apply_all(conn: sqlite3.Connection, folder: Path) -> None:
    for path in migration_files(folder):
        conn.executescript(path.read_text())


def apply_file(conn: sqlite3.Connection, path: Path) -> None:
    conn.executescript(path.read_text())


def undo_file(conn: sqlite3.Connection, path: Path) -> None:
    down = path.with_name(path.name[:-4] + ".down.sql")
    conn.executescript(down.read_text())


def schema_dump(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return "\n".join(row[0] for row in rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="orchestrator.db.migrate")
    parser.add_argument("--action", required=True, choices=("apply", "undo"))
    parser.add_argument("--db", required=True)
    parser.add_argument("--folder")
    parser.add_argument("--file")
    args = parser.parse_args(argv)
    conn = open_db(Path(args.db))
    try:
        if args.action == "apply":
            if args.file:
                apply_file(conn, Path(args.file))
            elif args.folder:
                apply_all(conn, Path(args.folder))
            else:
                print("apply needs --file or --folder", file=sys.stderr)
                return 2
        elif args.file:
            undo_file(conn, Path(args.file))
        elif args.folder:
            downs = [path for path in migration_files(Path(args.folder)) if path.with_name(path.name[:-4] + ".down.sql").is_file()]
            if not downs:
                print("no undo file", file=sys.stderr)
                return 1
            for path in reversed(downs):
                undo_file(conn, path)
        else:
            print("undo needs --file or --folder", file=sys.stderr)
            return 2
        checkpoint(conn)
    except Exception as exc:
        print(type(exc).__name__, file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
