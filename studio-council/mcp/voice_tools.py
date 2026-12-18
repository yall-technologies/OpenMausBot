"""One job: the five phone-line tools. The first three only read."""

from pathlib import Path

from orchestrator.db import voice_io
from orchestrator.db.audit_io import insert_audit
from orchestrator.db.ids import new_id


def status(conn, workspace: str | None = None) -> str:
    return voice_io.workspace_status(conn, workspace)


def report_today(studio: Path, day: str) -> str:
    path = studio / "reports" / "daily" / f"{day}.md"
    if not path.is_file():
        return "no report"
    return "\n".join(path.read_text().splitlines()[:10])


def audit_report(conn, audit_id: str) -> str:
    path = voice_io.audit_path(conn, audit_id)
    if not path or not Path(path).is_file():
        return "no report"
    return Path(path).read_text()


def start_local_audit(conn, target: str, now: str) -> str:
    audit_id = new_id()
    insert_audit(conn, {
        "id": audit_id, "workspace": target, "started_by": "andy-voice", "trigger": "voice",
        "state": "running", "report_path": None, "started_at": now,
    })
    return audit_id


def pass_to_andy(conn, text: str, now: str) -> str:
    message_id = new_id()
    voice_io.insert_pass(conn, message_id, text, now)
    return message_id


TOOLS = (status, report_today, audit_report, start_local_audit, pass_to_andy)
