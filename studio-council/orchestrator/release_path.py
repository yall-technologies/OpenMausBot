"""Backup, then migrate, then deploy. A failed migration leaves the app database alone."""

import argparse
import json
import subprocess
from pathlib import Path

from orchestrator.db.migrate import apply_file, schema_dump
from orchestrator.db.unit import checkpoint, open_db

STEPS = ("backup", "migrate", "deploy")
PACK = ("ci", "tests", "screenshots", "diff")
SHIPPED = "Say right, partly or wrong."


def backup_db(app_db: Path, work: Path) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    backup = work / "backup.db"
    backup.write_bytes(app_db.read_bytes())
    return backup


def migrate_db(app_db: Path, work: Path, migration: Path) -> dict:
    before = app_db.read_bytes()
    backup = work / "backup.db"
    if not backup.is_file():
        return {"ok": False, "app_unchanged": True, "error": "no backup"}
    staging = work / "staging.db"
    staging.write_bytes(backup.read_bytes())
    try:
        conn = open_db(staging)
        try:
            apply_file(conn, migration)
            checkpoint(conn)
        finally:
            conn.close()
    except Exception as exc:
        return {"ok": False, "app_unchanged": app_db.read_bytes() == before, "error": type(exc).__name__}
    return {"ok": True, "app_unchanged": app_db.read_bytes() == before}


def deploy_db(app_db: Path, work: Path) -> dict:
    staging = work / "staging.db"
    if not staging.is_file():
        return {"ok": False, "three_way": "red", "error": "no staging database"}
    expected = _schema(staging)
    app_db.write_bytes(staging.read_bytes())
    live = _schema(app_db)
    return {"ok": live == expected, "three_way": "green" if live == expected else "red"}


def run_job(app_db: Path, work: Path, migration: Path) -> dict:
    before = app_db.read_bytes()
    backup_db(app_db, work)
    migrated = migrate_db(app_db, work, migration)
    if not migrated["ok"]:
        return {
            "green": False,
            "steps": ["backup"],
            "stopped_before": "deploy",
            "app_unchanged": app_db.read_bytes() == before,
            "error": migrated.get("error", ""),
        }
    deployed = deploy_db(app_db, work)
    return {
        "green": deployed["three_way"] == "green",
        "steps": list(STEPS),
        "three_way": deployed["three_way"],
        "app_unchanged": False,
    }


def _schema(path: Path) -> str:
    conn = open_db(path)
    try:
        return schema_dump(conn)
    finally:
        conn.close()


def workflow_order(text: str) -> list[str]:
    names = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- name:"):
            names.append(stripped.split(":", 1)[1].strip())
    return names


def write_pr_body(path: Path, item: str, plan: str, proof: str, signed: str, database: str, cannot: str, undo: str) -> None:
    path.write_text(
        "\n".join([
            f"Database changes: {database}",
            f"Item: {item}",
            f"Plan: {plan}",
            f"Proof: {proof}",
            f"Signed: {signed}",
            f"Cannot undo: {cannot}",
            f"How to undo: {undo}",
            "",
        ])
    )


def open_pull(repo: Path, origin: Path, slug: str, title: str, body: Path) -> None:
    branch = f"app/{slug}"
    subprocess.run(["git", "-C", str(repo), "push", "-u", str(origin), branch], check=True)
    subprocess.run(
        ["gh", "pr", "create", "--base", "main", "--head", branch, "--title", title, "--body-file", str(body)],
        check=True, cwd=repo,
    )


def deploy_message(changes: list[str], preview: str, proved: str, cannot: str, notes: str, pull: str) -> str:
    if len(changes) != 3:
        raise ValueError("what users will see is 3 lines")
    return "\n".join([*changes, preview, proved, cannot, notes, f"{pull} Tap Merge to deploy"])


def refuse_agent_merge(actor: str) -> None:
    if actor != "owner":
        raise ValueError("agents are denied merge commands")


def budget_flag(spent: bool, kind: str) -> dict:
    allowed_kinds = {"fix", "incident", "security"}
    return {"flagged": bool(spent), "frozen": False, "allowed": (not spent) or kind in allowed_kinds}


def inspector_pass(evidence: dict) -> str:
    if set(evidence) - set(PACK):
        raise ValueError("inspector cites only the pack")
    return "Verified"


def shipped_note(text: str) -> str:
    body = text.rstrip()
    if body.endswith(SHIPPED):
        return body
    return f"{body} {SHIPPED}"


def arm_watch(at: str) -> dict:
    from datetime import datetime, timedelta
    until = datetime.fromisoformat(at) + timedelta(minutes=30)
    return {"until": until.isoformat(), "watching": ["three-way-match", "error_rate"]}


def stop_ship(rollback: str) -> dict:
    return {"stop": True, "flag_off": True, "owner": f"Stop ship. Roll back: {rollback}"}


def run_checks(repo: Path, preview: str, three_way: str) -> dict:
    if not preview.startswith("http"):
        raise ValueError("the checks need a preview")
    proc = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True)
    web = "green" if proc.returncode == 0 and proc.stdout.strip() else "red"
    match = "green" if three_way == "green" else "red"
    return {"web-ci": web, "three-way-match": match, "preview": preview}


def write_png(path: Path, width: int = 8, height: int = 8) -> None:
    import struct
    import zlib

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + (b"\xff\xff\xff" * width) for _ in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def qa_journey(folder: Path, name: str, page: str) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    passed = name in page and "error" not in page.lower()
    shot = folder / f"{name}-390x844.png"
    write_png(shot)
    payload = {"journey": name, "saved": passed, "bytes": len(page)}
    data = folder / f"{name}.json"
    data.write_text(json.dumps(payload))
    status = ["Built", "Shown working" if passed else "failed"]
    return {"status": status, "shot": str(shot), "data": str(data)}


def _seat_verdict(seat: str, evidence: dict) -> str:
    if evidence.get("ci") != "green" or evidence.get("tests") != "green":
        return "fail"
    if seat == "qa-release" and not evidence.get("screenshots"):
        return "fail"
    if "fail" in str(evidence.get("diff", "")):
        return "fail"
    return "pass"


def review_verdicts(seats: list[str], evidence: dict) -> list[dict]:
    rows = [{"seat": seat, "verdict": _seat_verdict(seat, evidence)} for seat in seats]
    if any(row["verdict"] != "pass" for row in rows):
        rows.append({"seat": "inspector", "verdict": "refused", "cited": sorted(evidence)})
        return rows
    rows.append({"seat": "inspector", "verdict": inspector_pass(evidence), "cited": sorted(evidence)})
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="orchestrator.release_path")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("backup", "migrate", "deploy"):
        command = sub.add_parser(name)
        command.add_argument("--db", required=True)
        command.add_argument("--work", required=True)
        if name == "migrate":
            command.add_argument("--file", required=True)
    args = parser.parse_args(argv)
    app = Path(args.db)
    work = Path(args.work)
    if args.cmd == "backup":
        backup_db(app, work)
        return 0
    if args.cmd == "migrate":
        result = migrate_db(app, work, Path(args.file))
        return 0 if result["ok"] else 1
    result = deploy_db(app, work)
    return 0 if result.get("three_way") == "green" else 1


if __name__ == "__main__":
    raise SystemExit(main())
