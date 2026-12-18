"""The migration runner applies each file once and refuses an edited one."""

import shutil
import sqlite3
import tempfile
from pathlib import Path

import pytest

from orchestrator.db.migrate import EditedMigration, apply_all, schema_dump

MIGRATIONS = Path(__file__).resolve().parents[1] / "db" / "migrations"


def _conn(directory: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(directory / "t.db", isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def test_the_stack_applies_twice_on_an_empty_database():
    with tempfile.TemporaryDirectory() as raw:
        conn = _conn(Path(raw))
        assert apply_all(conn, MIGRATIONS)
        first = schema_dump(conn)
        assert apply_all(conn, MIGRATIONS) == []
        assert schema_dump(conn) == first


def test_a_database_from_before_the_ledger_catches_up():
    with tempfile.TemporaryDirectory() as raw:
        conn = _conn(Path(raw))
        apply_all(conn, MIGRATIONS)
        first = schema_dump(conn)
        conn.execute("DROP TABLE schema_migrations")
        apply_all(conn, MIGRATIONS)
        assert schema_dump(conn) == first


def test_an_edited_migration_is_refused():
    with tempfile.TemporaryDirectory() as raw:
        folder = Path(raw) / "migrations"
        folder.mkdir()
        shutil.copy(MIGRATIONS / "0001_studio_core.sql", folder)
        conn = _conn(Path(raw))
        apply_all(conn, folder)
        path = folder / "0001_studio_core.sql"
        path.write_text(path.read_text() + "\n-- edited\n")
        with pytest.raises(EditedMigration):
            apply_all(conn, folder)
