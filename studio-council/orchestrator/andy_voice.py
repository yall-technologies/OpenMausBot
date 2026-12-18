"""One job: answer the phone line without deciding, and pass the words on unchanged."""

import json
from pathlib import Path

from mcp.voice_tools import TOOLS, pass_to_andy, report_today, start_local_audit, status
from orchestrator.db.voice_io import insert_approval
from orchestrator.name_confirm import act

ROOT = Path(__file__).resolve().parents[1]
VOICE = ROOT / "control" / "voice.json"


def settings() -> dict:
    return json.loads(VOICE.read_text())


def routes_to(target: str) -> str:
    return "council" if target == "ceo" else "andy-voice"


def bounded(text: str) -> str:
    sentences = [part.strip() for part in text.replace("?", "?.").split(".") if part.strip()]
    if len(sentences) > 3 or "/" in text or "`" in text:
        raise ValueError("a phone reply is at most three sentences and has no path or code")
    return text


def handle(conn, studio: Path, text: str, now: str, names: list[str] | None = None) -> dict:
    folded = text.strip()
    lower = folded.lower()
    if names:
        named = act(folded, names)
        if named["confirm"]:
            return {"spoken": bounded(named["confirm"]), "action": None}
    if lower in {"status?", "status"}:
        return {"spoken": bounded(status(conn, None)), "action": "status"}
    if lower.startswith("status "):
        return {"spoken": bounded(status(conn, folded.split(None, 1)[1])), "action": "status"}
    if lower == "read me the report":
        return {"spoken": report_today(studio, now[:10]) or "no report", "action": "report"}
    if lower.startswith("yes, deploy"):
        link = "merge-" + now.replace(" ", "T").replace(":", "")
        insert_approval(conn, folded, now, link)
        return {"spoken": bounded("Recorded. Andy has the merge link."), "action": "approval", "link": link, "merged": False}
    if lower.startswith("local audit"):
        target = folded[len("local audit"):].strip() or "everything"
        start_local_audit(conn, target, now)
        return {"spoken": bounded(f"Paused {target}. Auditing now."), "action": "audit"}
    message_id = pass_to_andy(conn, folded, now)
    return {
        "spoken": bounded("Andy's council has it, about a minute."),
        "action": "passed",
        "message_id": message_id,
    }
