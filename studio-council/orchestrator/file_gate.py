"""Refuse a file that does not belong, a versioned name, or a cap with no ledger id."""

import json
import re
from pathlib import Path

ALLOW = json.loads(Path(__file__).resolve().parents[1].joinpath("control", "file_allowlist.json").read_text())
VERSIONED = re.compile(r"_v\d|final|new|copy|additions|delta|\d{4}-\d{2}-\d{2}", re.I)
CAP = (" cap ", " stop ", "ask the owner")
DOCS_FILES = {
    "STUDIO_PRD.md", "ARCHIVE_LATER.md", "ARCHIVE_LATER.json", "CORRECTIONS_LOG.md",
    "BUSINESS_PRINCIPLES.md", "ORG_DESIGN.md", "GROK_NEXT_PROMPT.md",
}
DOCS_DIRS = ("build_log/", "bakeoff/", "simulation/", "old/")


def docs_allowed(path: str) -> bool:
    for prefix in ("studio-council/docs/", "docs/"):
        if path.startswith(prefix):
            rest = path[len(prefix):]
            return rest in DOCS_FILES or rest.startswith(DOCS_DIRS)
    return True


def decide(path: str) -> str | None:
    if path.startswith("studio-council/scratch/") or path.startswith("scratch/") or "/.scratch/" in path:
        return None
    if not docs_allowed(path):
        return "refused; docs allowlist"
    if path.endswith("/notes.md") and "/bots/" in path:
        return "refused; no per-bot notes file"
    home = "studio-council/docs/STUDIO_PRD.md"
    if not any(path.startswith(row["pattern"].rstrip("*")) for row in ALLOW):
        return f"refused; belongs in {home}"
    if VERSIONED.search(Path(path).name):
        return f"refused; versions live in git; belongs in {home}"
    return None


def wording(text: str, ledger_id: str | None) -> str | None:
    lowered = f" {text.lower()} "
    if any(mark in lowered for mark in CAP) and not ledger_id:
        return "refused; cap wording needs a ledger id"
    return None


def soul_ok(text: str, *, limit: int = 600) -> str | None:
    if re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text):
        return "refused; a soul holds no dated fact"
    if len(text.split()) > limit:
        return "refused; soul over the limit"
    return None
