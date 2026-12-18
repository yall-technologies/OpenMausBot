"""One workspace row per idea, and the git worktree that belongs to it. A second create returns the first row."""

import sqlite3
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from orchestrator.db.find_workspace import find_workspace
from orchestrator.db.ids import new_id
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.similarity import cosine, embed


def create(conn: sqlite3.Connection, slug: str, title: str, summary: str, path: str, branch: str, created_at: str) -> sqlite3.Row:
    conn.row_factory = sqlite3.Row
    found = find_workspace(conn, slug)
    if found is not None:
        return found
    insert_workspace(conn, slug, title, summary, path, branch, created_at)
    row = find_workspace(conn, slug)
    if row is None:
        raise LookupError(slug)
    return row


def resolve(control, slug_or_text: str, similar=None):
    exact = control.workspace(slug_or_text)
    if exact:
        return exact
    rows = control.workspaces()
    if similar is not None:
        score, row = similar(slug_or_text, rows)
        return row if score >= 0.85 else None
    vector = embed(slug_or_text)
    best = None
    best_score = 0.0
    for row in rows:
        score = cosine(vector, embed(f"{row['title']} {row['summary']}"))
        if score > best_score:
            best, best_score = row, score
    if best is not None and best_score >= 0.85:
        return best
    return None


def create_worktree(control, slug: str, title: str, summary: str, horse: Path, worktrees: Path, now: str) -> str:
    if resolve(control, slug) is not None:
        raise FileExistsError(slug)
    path = worktrees / slug
    branch = f"app/{slug}"
    insert_workspace(control.conn, slug, title, summary, str(path), branch, now)
    subprocess.run(
        ["git", "-C", str(horse), "worktree", "add", str(path), "-b", branch, "origin/main"],
        check=True, capture_output=True, text=True,
    )
    return branch


def commit_milestone(worktree: Path, message: str) -> str:
    target = worktree / "MILESTONE"
    previous = target.read_text() if target.exists() else ""
    target.write_text(previous + message + "\n")
    subprocess.run(["git", "-C", str(worktree), "add", "MILESTONE"], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(worktree), "-c", "user.email=studio@example.com", "-c", "user.name=Studio", "commit", "-m", message],
        check=True, capture_output=True,
    )
    branch = subprocess.run(
        ["git", "-C", str(worktree), "branch", "--show-current"],
        check=True, capture_output=True, text=True,
    )
    return branch.stdout.strip()


def remove_done(control, horse: Path, worktree: Path, branch: str, now: datetime) -> dict:
    status = subprocess.run(["git", "-C", str(worktree), "status", "--porcelain"], check=True, capture_output=True, text=True)
    if status.stdout.strip():
        return {"removed": False, "report": status.stdout}
    subprocess.run(["git", "-C", str(horse), "worktree", "remove", str(worktree)], check=True, capture_output=True)
    keep_until = (now + timedelta(days=30)).isoformat(timespec="seconds")
    control.remember_branch(branch, keep_until)
    return {"removed": True, "branch": branch, "keep_until": keep_until}


def reopen(control, slug: str) -> dict:
    row = control.workspace(slug)
    if not row:
        raise KeyError(slug)
    return {"slug": slug, "reused": True, "id": new_id()}
