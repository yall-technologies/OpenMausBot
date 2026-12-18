"""One job: apply and undo the studio SQL migrations on a connection.

Each file runs once. The ledger table schema_migrations keeps its name and
checksum, and a file whose text changed after it ran is refused. An
ALTER TABLE ... ADD COLUMN for a column that already exists is skipped, so a
database built before the ledger existed can still be brought up to date.
"""

import argparse
import hashlib
import re
import sqlite3
import sys
from pathlib import Path

from orchestrator.db.unit import checkpoint, open_db


FORBIDDEN = "20261217170000_idea_to_operation.sql"

LEDGER = (
    "CREATE TABLE IF NOT EXISTS schema_migrations ("
    "name TEXT PRIMARY KEY, checksum TEXT NOT NULL, "
    "applied_at TEXT NOT NULL DEFAULT (datetime('now')))"
)

ADD_COLUMN = re.compile(
    r'^\s*ALTER\s+TABLE\s+"?(\w+)"?\s+ADD\s+(?:COLUMN\s+)?"?(\w+)"?',
    re.IGNORECASE,
)


class EditedMigration(RuntimeError):
    """A migration file changed after it was applied. Write a new file instead."""


def migration_files(folder: Path) -> list[Path]:
    return sorted(
        path for path in folder.glob("[0-9]*.sql")
        if not path.name.endswith(".down.sql") and path.name != FORBIDDEN
    )


def checksum(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def statements(sql: str) -> list[str]:
    out, buf = [], ""
    for piece in sql.split(";"):
        buf += piece + ";"
        if sqlite3.complete_statement(buf):
            if buf.strip(" \t\r\n;"):
                out.append(buf)
            buf = ""
    if buf.strip(" \t\r\n;"):
        out.append(buf)
    return out


def has_column(conn: sqlite3.Connection, table: str, column: str) -> bool:
    rows = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
    return any(row[1].lower() == column.lower() for row in rows)


def run_script(conn: sqlite3.Connection, sql: str, after: tuple = ()) -> None:
    owns = not conn.in_transaction
    if owns:
        conn.execute("BEGIN")
    try:
        for statement in statements(sql):
            match = ADD_COLUMN.match(_strip_comments(statement))
            if match and has_column(conn, match.group(1), match.group(2)):
                continue
            conn.execute(statement)
        if after:
            conn.execute(*after)
    except BaseException:
        if owns:
            conn.execute("ROLLBACK")
        raise
    if owns:
        conn.execute("COMMIT")


def _strip_comments(statement: str) -> str:
    lines = [line for line in statement.splitlines() if not line.strip().startswith("--")]
    return "\n".join(lines)


def applied(conn: sqlite3.Connection) -> dict[str, str]:
    conn.execute(LEDGER)
    return dict(conn.execute("SELECT name, checksum FROM schema_migrations").fetchall())


def apply_all(conn: sqlite3.Connection, folder: Path) -> list[str]:
    done = applied(conn)
    ran = []
    for path in migration_files(folder):
        if path.name in done:
            if done[path.name] != checksum(path):
                raise EditedMigration(f"{path.name} changed after it was applied")
            continue
        apply_file(conn, path)
        ran.append(path.name)
    return ran


def apply_file(conn: sqlite3.Connection, path: Path) -> None:
    conn.execute(LEDGER)
    record = (
        "INSERT OR REPLACE INTO schema_migrations (name, checksum) VALUES (?, ?)",
        (path.name, checksum(path)),
    )
    run_script(conn, path.read_text(), record)


def undo_file(conn: sqlite3.Connection, path: Path) -> None:
    down = path.with_name(path.name[:-4] + ".down.sql")
    conn.execute(LEDGER)
    run_script(conn, down.read_text(), ("DELETE FROM schema_migrations WHERE name = ?", (path.name,)))


def schema_dump(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' "
        "AND name != 'schema_migrations' ORDER BY name"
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
