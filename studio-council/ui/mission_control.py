"""One job: show today's health numbers, and insert one audit from the button."""

import json
from pathlib import Path

from orchestrator.db.audit_io import count_audits, insert_audit, workspaces
from orchestrator.db.ids import new_id


def render(studio: Path, now: str, conn=None) -> str:
    buttons = ""
    if conn is not None:
        count_audits(conn)
        rows = "".join(
            f'<tr data-workspace="{slug}"><button data-audit="{slug}">Local audit</button></tr>'
            for slug in workspaces(conn)
        )
        buttons = '<header><button data-audit="everything">Local audit</button></header>' + rows
    path = studio / "reports" / "daily" / f"{now[:10]}.json"
    if not path.is_file() and now[11:16] >= "07:00":
        return '<p style="color:red">NO REPORT</p>\n'
    if not path.is_file():
        return "<p>NO REPORT</p>\n"
    data = json.loads(path.read_text())
    nine = data["nine"]
    lines = ["<section id=\"health\">"]
    for key, value in nine.items():
        lines.append(f"<span data-number=\"{key}\">{value}</span>")
    lines.append(
        "<p id=\"screen-score\">PostHog numbers are thin until outside users arrive. "
        "The browser run and the Owner's words carry the loop.</p>"
    )
    lines.append("</section>")
    return "\n".join(lines) + "\n" + buttons


def press_audit(conn, workspace: str, now: str) -> str:
    audit_id = new_id()
    insert_audit(conn, {
        "id": audit_id, "workspace": workspace, "started_by": "button", "trigger": "button",
        "state": "running", "report_path": None, "started_at": now,
    })
    return audit_id
