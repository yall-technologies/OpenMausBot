"""One job: build one day pack of at most 6,000 tokens for each bot."""

from pathlib import Path

from orchestrator.bot_route import COUNCILS
from orchestrator.db import night_io

TOKEN_CAP = 6000


def clip(text: str, limit: int = TOKEN_CAP) -> str:
    words = text.split()
    if len(words) <= limit:
        return text if text.endswith("\n") else text + "\n"
    return " ".join(words[:limit]) + "\n"


def render(role: str, parts: dict) -> str:
    lines = [f"# {role}", "## asked", f"role {role}"]
    lines.append("## failures")
    for row in parts["failures"]:
        lines.append(f"failure: {row['text']}")
        if row["cause_id"]:
            lines.append(f"evidence:{row['cause_id']}")
    lines.append("## recall")
    for row in parts["recalls"]:
        lines.append(f"{row['query']}")
        lines.append(f"evidence:{row['id']}")
    lines.append("## verdicts")
    for row in parts["verdicts"]:
        lines.append(f"{row['verdict']}: {row['words']}")
        lines.append(f"evidence:{row['id']}")
    lines.append("## complaints")
    for row in parts["complaints"]:
        lines.append(f"evidence:{row['id']}")
        lines.append(f"times_said {row['times_said']}")
        lines.append(f"complaint: {row['words']}")
    return clip("\n".join(lines))


def write_packs(conn, folder: Path, guard) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for role in COUNCILS:
        path = guard(folder / f"{role}.md")
        path.write_text(render(role, night_io.pack_parts(conn, role)))
        written.append(path)
    return written
