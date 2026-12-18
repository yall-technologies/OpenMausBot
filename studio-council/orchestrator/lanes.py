"""Lane limit 2, hard refusal above 3, and a diff that stays inside one slug."""

import json
import subprocess
from pathlib import Path

from orchestrator.db.release_store import claim_lane, lane_locks

ROOT = Path(__file__).resolve().parents[1]
LANES = ROOT / "control" / "lanes.json"


def load_lanes(path: Path | None = None) -> dict:
    data = json.loads((path or LANES).read_text())
    hands = int(data["hands"])
    hard_max = int(data["hard_max"])
    if hands > 3 or hard_max > 3:
        raise ValueError("hard refusal: lanes never go above 3")
    if hands > 2:
        raise ValueError("lane limit is 2")
    if hard_max < hands:
        raise ValueError("hard max is below the lane limit")
    return {"hands": hands, "hard_max": hard_max}


def request_width(width: int) -> None:
    if width > 3:
        raise ValueError("hard refusal: above 3")
    if width > 2:
        raise ValueError("lane limit is 2")


def claim(conn, slug: str, at: str, path: Path | None = None) -> dict:
    lanes = load_lanes(path)
    held = lane_locks(conn)
    if any(row["slug"] == slug for row in held):
        return {"slug": slug, "lane": next(row["lane"] for row in held if row["slug"] == slug), "active": len(held)}
    if len(held) >= lanes["hard_max"]:
        raise ValueError("hard refusal: above 3")
    if len(held) >= lanes["hands"]:
        raise ValueError("lane limit")
    lane = len(held) + 1
    claim_lane(conn, slug, lane, at)
    return {"slug": slug, "lane": lane, "active": lane}


def changed_files(worktree: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(worktree), "diff", "--name-only", "origin/main"],
        check=True, capture_output=True, text=True,
    )
    return [line for line in proc.stdout.splitlines() if line.strip()]


def mark_shown(control, worktree: Path, slug: str) -> list[str]:
    names = changed_files(worktree)
    foreign = [name for name in names if not name.startswith(f"{slug}/")]
    if foreign:
        raise ValueError(f"{slug} touches {foreign[0]}")
    control.set_state(slug, "Shown working")
    return names
