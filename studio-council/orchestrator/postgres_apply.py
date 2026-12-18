"""One job: apply and undo the local Postgres migrations with psql."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "db" / "postgres"


FORBIDDEN = "20261217170000_idea_to_operation.sql"


def files(down: bool) -> list[Path]:
    if down:
        found = sorted(
            path for path in FOLDER.glob("[0-9]*_*.down.sql") if path.name != FORBIDDEN
        )
        return list(reversed(found))
    return sorted(
        path for path in FOLDER.glob("[0-9]*_*.sql")
        if not path.name.endswith(".down.sql") and path.name != FORBIDDEN
    )


def psql(database: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sudo", "-u", "postgres", "psql", "-d", database, "-v", "ON_ERROR_STOP=1", *args],
        capture_output=True, text=True, check=False,
    )


def apply(database: str) -> None:
    for path in files(False):
        completed = psql(database, ["-f", str(path)])
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr or completed.stdout)


def undo(database: str) -> None:
    for path in files(True):
        completed = psql(database, ["-f", str(path)])
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr or completed.stdout)
