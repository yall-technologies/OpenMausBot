"""Night run: distillation pairs, a restorable backup, and the morning note."""

from pathlib import Path

from orchestrator.db.unit import copy_db, open_db, ping_db
from orchestrator.distill_export import write_pairs


def run_night(db_path: Path, dest: Path, pairs: list[dict], forecast: str, actual: str) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    jsonl = dest / "pairs.jsonl"
    count = write_pairs(pairs, jsonl)
    backup = dest / "tracker.db"
    copy_db(db_path, backup)
    note = dest / "morning.txt"
    note.write_text(f"9.3 forecast {forecast} actual {actual}\n")
    restored = dest / "restored.db"
    copy_db(backup, restored)
    conn = open_db(restored)
    try:
        ping_db(conn)
    finally:
        conn.close()
    return {"pairs": count, "backup": str(backup), "note": note.read_text(), "restored": True}
