"""One job: answer a rule from the current spec row and its source line."""

from pathlib import Path

from orchestrator.db import spec_io


def load(conn, prd: Path, heading: str) -> None:
    for number, line in enumerate(prd.read_text().splitlines(), start=1):
        if line.startswith("#") and heading in line:
            row_id = f"{heading}-{number}-{spec_io.count(conn, heading)}"
            spec_io.replace(conn, heading, line.lstrip("#").strip(), number, row_id)
            return
    raise LookupError(heading)


def ask(conn, heading: str) -> dict:
    row = spec_io.current(conn, heading)
    if row is None:
        raise LookupError(heading)
    return {"body": row[0], "source_line": row[1]}
