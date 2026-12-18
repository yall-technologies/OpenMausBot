"""One job: plant root-cause failures in a temporary tracker."""

import json
import sqlite3
from pathlib import Path

from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.db.migrate import apply_all
from orchestrator.training_http import open_tracker

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = ROOT / "db" / "migrations"
NOW = "2026-12-18 12:00:00"


HELD_BACK = """import json, sys
from pathlib import Path
brief = json.loads(Path("brief.json").read_text())
rule = Path("rule.txt").read_text().strip()
if rule == "memory":
    ok = bool(brief.get("added_memory"))
elif rule == "owner_words":
    ok = brief.get("compiled_from") == "owner_words" and brief.get("hands_model") == brief.get("original_model")
elif rule == "other_model":
    ok = brief.get("hands_model") not in ("", brief.get("original_model"))
else:
    ok = False
sys.exit(0 if ok else 1)
"""


def connect(directory: Path) -> sqlite3.Connection:
    conn = open_tracker(directory / "tracker.db")
    apply_all(conn, MIGRATIONS)
    return conn


def worktree(path: Path, pass_if: str) -> None:
    path.mkdir(parents=True)
    (path / "task.txt").write_text("same task\n")
    (path / "rule.txt").write_text(pass_if + "\n")
    (path / "held_back.py").write_text(HELD_BACK)
    (path / "check.json").write_text(json.dumps({"argv": ["python3", "held_back.py"]}))
    (path / "brief.json").write_text(json.dumps({
        "added_memory": "", "compiled_from": "", "hands_model": "hands-a",
        "original_model": "hands-a", "returned_ids": [],
    }, sort_keys=True))


def plant(conn, directory: Path, ref: str, *, text: str, signature: str = "", skipped: bool = False,
          coverage: bool = False, with_check: bool = True, memory: str | None = None,
          returned: list | None = None, intent_missing: list | None = None, locked_pass: bool = False,
          owner_wrong: bool = False, pass_if: str = "none") -> Path:
    tree = directory / ref
    worktree(tree, pass_if)
    slug = ref
    insert_workspace(conn, slug, ref, text, str(tree), f"branch-{ref}", NOW)
    conn.execute(
        "INSERT INTO milestones (id, workspace, seq, title) VALUES (?, ?, 1, ?)",
        (ref + "ms", slug, ref),
    )
    conn.execute(
        "INSERT INTO events (id, workspace, milestone, kind, created_at) VALUES (?, ?, ?, 'gate', ?)",
        (ref + "ev", slug, ref + "ms", NOW),
    )
    conn.execute(
        "INSERT INTO open_failures (failure_kind, failure_ref, workspace, item_id, milestone_id, role,"
        " worktree, event_id, text, created_at) VALUES ('gate', ?, ?, ?, ?, 'engineering', ?, ?, ?, ?)",
        (ref, slug, ref + "item", ref + "ms", str(tree), ref + "ev", text, NOW),
    )
    exit_code = 0 if locked_pass else 1
    conn.execute(
        "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, failure_signature, created_at)"
        " VALUES (?, ?, 1, 'check', ?, ?, ?, ?)",
        (ref, ref + "ms", exit_code, str(tree / "out.txt"), signature, NOW),
    )
    if skipped:
        conn.execute(
            "INSERT INTO step_runs (id, workspace, item_id, step, status, started_at) VALUES (?, ?, ?, 6, 'skipped', ?)",
            (ref + "step", slug, ref + "item", NOW),
        )
    if coverage:
        conn.execute(
            "INSERT INTO coverage_gaps (id, workspace, council) VALUES (?, ?, 'growth')",
            (ref + "gap", slug),
        )
    if with_check:
        conn.execute(
            "INSERT INTO checks (id, milestone, kind, raised_by, claim, command) VALUES (?, ?, 'acceptance', 'owner', ?, 'check')",
            (ref + "check", ref + "ms", text),
        )
    conn.execute(
        "INSERT INTO briefs (id, item_id, returned_ids, intent_missing, body, model, owner_words)"
        " VALUES (?, ?, ?, ?, ?, 'hands-a', ?)",
        (ref + "brief", ref + "item", json.dumps(returned or []), json.dumps(intent_missing or []), text, text),
    )
    conn.execute(
        "INSERT INTO recall_log (id, event_id, query, returned_ids) VALUES (?, ?, ?, ?)",
        (ref + "recall", ref + "ev", text, json.dumps(returned or [])),
    )
    if memory:
        conn.execute(
            "INSERT INTO organizational_memory (id, kind, title, body, workspace, trust, created_at)"
            " VALUES (?, 'lesson', 'planted', ?, ?, 'proven', ?)",
            (memory, text, slug, NOW),
        )
    if owner_wrong:
        conn.execute(
            "INSERT INTO inbox_raw (message_id, text, created_at) VALUES (?, 'wrong', ?)",
            (ref + "msg", NOW),
        )
        conn.execute(
            "INSERT INTO owner_verdicts (id, message_id, target_kind, target_id, verdict, source, words, created_at)"
            " VALUES (?, ?, 'item', ?, 'wrong', 'one_word', 'wrong', ?)",
            (ref + "verd", ref + "msg", ref + "item", NOW),
        )
    return tree
