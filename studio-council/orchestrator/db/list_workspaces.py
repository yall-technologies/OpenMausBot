"""List workspace rows for a resolve."""

import sqlite3


def list_workspaces(conn: sqlite3.Connection):
    return conn.execute("SELECT * FROM workspaces ORDER BY slug").fetchall()
