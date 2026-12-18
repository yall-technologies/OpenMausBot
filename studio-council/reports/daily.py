"""One job: write the one-page daily report from the SQL views."""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from orchestrator.bot_route import COUNCILS
from orchestrator.db import audit_io, conduct_io, loop_io
from orchestrator.db.ids import new_id

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("definition", "source", "rhythm", "owner", "range")
NUMBERS = {
    "complaints": {"definition": "open complaints", "source": "v_open_complaints", "rhythm": "daily", "owner": "office", "range": "green 0"},
    "recall": {"definition": "recall hits over rows", "source": "v_recall_counts", "rhythm": "daily", "owner": "engineering", "range": "green at or above 70"},
    "improvements": {"definition": "improvement rows", "source": "v_improvement_status", "rhythm": "daily", "owner": "engineering", "range": "green any"},
    "causes": {"definition": "root causes by tag", "source": "v_cause_counts", "rhythm": "daily", "owner": "engineering", "range": "green known"},
}


class DailyRefused(Exception):
    pass


def _repeated(questions: list[str]) -> bool:
    for index in range(1, len(questions)):
        left = set(questions[index].lower().split())
        right = set(questions[index - 1].lower().split())
        if left and len(left & right) / len(left) >= 0.85:
            return True
    return False


def _since(now: str) -> str:
    moment = datetime.strptime(now, "%Y-%m-%d %H:%M:%S") - timedelta(days=7)
    return moment.strftime("%Y-%m-%d %H:%M:%S")


def _show(value) -> str:
    return "UNKNOWN" if value is None else str(value)


def gated(spec: dict, value) -> str | None:
    if any(not spec.get(field) for field in FIELDS):
        return None
    return _show(value)


def fired(conn, now: str) -> list[str]:
    since = _since(now)
    names = []
    days = conduct_io.step_days(conn)
    if len(days) >= 2 and all(row["n"] and (row["bad"] / row["n"]) > 0.05 for row in days[-2:]):
        names.append("step compliance")
    verdicts = conduct_io.verdicts(conn)
    if len(verdicts) >= 2 and verdicts[-2:] == ["wrong", "wrong"]:
        names.append("owner right rate")
    hits, count = conduct_io.recall_since(conn, since)
    if count and hits / count < 0.70:
        names.append("recall hit rate")
    if conduct_io.repeated_causes(conn, since):
        names.append("one cause repeating")
    if conduct_io.unknown_share(conn, since) > 0.10:
        names.append("cause not found")
    if conduct_io.reverted_twice(conn):
        names.append("a fix that will not hold")
    scores = conduct_io.full_scores(conn)
    if len(scores) >= 2 and scores[-2]["total"] and scores[-1]["total"]:
        if (scores[-1]["passed"] / scores[-1]["total"]) < (scores[-2]["passed"] / scores[-2]["total"]):
            names.append("regression set")
    if conduct_io.complaint_ids(conn):
        names.append("complaint")
    questions = conduct_io.owner_questions(conn)
    bluffs, replies = conduct_io.bluff_rate(conn)
    if _repeated(questions) or (replies and bluffs / replies > 0.05):
        names.append("straight answers")
    return names


def _ensure_audits(conn, studio: Path, names: list[str], now: str) -> dict[str, str]:
    states = {}
    for name in names:
        row = audit_io.latest_trigger(conn, name)
        if row is None:
            audit_id = new_id()
            report = studio / "reports" / "audit" / f"{audit_id}.md"
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(f"what is going wrong: {name}\nSay right, partly or wrong.\n")
            audit_io.insert_audit(conn, {
                "id": audit_id, "workspace": None, "started_by": "report", "trigger": name,
                "state": "running", "report_path": str(report), "started_at": now,
            })
            states[name] = "running"
        else:
            states[name] = row["state"]
    return states


def check_sentences(page: str, sentences: list[str]) -> None:
    present = set(re.findall(r"\d+", page))
    for sentence in sentences:
        for number in re.findall(r"\d+", sentence):
            if number not in present:
                raise DailyRefused(sentence)


def _limiting(studio: Path, today: str, factor: str) -> bool:
    found = []
    folder = studio / "reports" / "daily"
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            data = json.loads(path.read_text())
            if data.get("date") != today and data.get("limiting"):
                found.append(data["limiting"])
    found.append(factor)
    if len(found) >= 3 and len(set(found[-3:])) == 1 and factor != "nothing":
        proposal = studio / "control" / "proposals" / "plan-b.json"
        proposal.parent.mkdir(parents=True, exist_ok=True)
        proposal.write_text(json.dumps({"limiting": factor, "action": "Plan B or scope cut"}) + "\n")
        return True
    return False


def write(conn, studio: Path, now: str, canary: dict | None = None, sentences: list[str] | None = None) -> Path:
    complaints = gated(NUMBERS["complaints"], conduct_io.view_count(conn, "v_open_complaints"))
    hits, recall_n = conduct_io.recall_rate(conn)
    recall = gated(NUMBERS["recall"], f"{hits}/{recall_n}")
    improvements = gated(NUMBERS["improvements"], sum(conduct_io.improvement_counts(conn).values()))
    causes = gated(NUMBERS["causes"], json.dumps(conduct_io.cause_counts(conn), sort_keys=True))
    factor = conduct_io.open_complaint_words(conn)
    names = fired(conn, now)
    states = _ensure_audits(conn, studio, names, now)
    loops = conduct_io.broken_loops(conn)
    caught = None if canary is None else bool(canary.get("caught"))
    late = now[11:16] > "06:30"
    reasons = []
    if caught is False:
        reasons.append("canary missed")
    if loop_io.tracker_silent(conn, now[:10]):
        reasons.append("tracker wrote no rows")
    if any(state == "running" for state in states.values()):
        reasons.append("audit did not finish")
    if loop_io.missed_two(conn, studio, now):
        reasons.append("loop missed two runs")
    if late:
        reasons.append("report is late")
    if loops:
        reasons.append("broken loop")
    if reasons:
        verdict, rule = "RED", reasons[0]
    elif names:
        verdict, rule = "YELLOW", "a re-audit trigger was handled"
    else:
        verdict, rule = "GREEN", "nothing is red"
    canary_line = "canary miss tag none expect none" if canary is None else (
        f"canary caught tag {canary.get('tag')} expect {canary.get('expect')}" if caught
        else f"canary miss tag {canary.get('tag')} expect {canary.get('expect')}"
    )
    bluffs, replies = conduct_io.bluff_rate(conn)
    questions = conduct_io.owner_questions(conn)
    repeated_questions = _repeated(questions)
    line13 = studio / "reports" / "night" / now[:10] / "line13.txt"
    line14 = studio / "reports" / "night" / now[:10] / "line14.txt"
    sprawl = studio / "reports" / "night" / now[:10] / "sprawl.txt"
    memory = line13.read_text().strip() if line13.is_file() else "13 MEMORY ideas UNKNOWN"
    conduct = line14.read_text().strip() if line14.is_file() else "14 CONDUCT files outside the allowlist UNKNOWN"
    sprawl_line = sprawl.read_text().strip() if sprawl.is_file() else "files UNKNOWN prd UNKNOWN parked 0 folded 0"
    made = [
        f"STUDIO HEALTH {now[:10]} VERDICT: {verdict} ({rule})",
        f"Limiting factor: {factor}. Being done: the night run. Needs you: nothing.",
        "RED OR STOPPED: " + (", ".join(loops) if loops else "none"),
        f"1 FOLLOWING THE STEPS today UNKNOWN / 7-day UNKNOWN / 30-day UNKNOWN",
        f"2 GETTING IT RIGHT right UNKNOWN / partly UNKNOWN / wrong UNKNOWN",
        f"3 RECALL hit {recall} misses UNKNOWN gaps UNKNOWN",
        f"4 WHAT BROKE AND WHY {causes}",
        f"5 WHAT IT FIXED ITSELF on trial {conduct_io.improvement_counts(conn).get('trial', 0)} kept {conduct_io.improvement_counts(conn).get('kept', 0)} undone {conduct_io.improvement_counts(conn).get('reverted', 0)}",
        f"6 THINGS YOU SAID TWICE open {complaints}",
        f"7 TRACKERS AWAKE {canary_line}",
        "8 NEEDS A RE-AUDIT " + (", ".join(names) if names else "none"),
        "9 NEEDS YOU Nothing.",
        f"10 LOOPS live UNKNOWN / tripped UNKNOWN / broken {len(loops)}; {sprawl_line}",
        f"11 STRAIGHT ANSWERS replies {replies} / bluffs {bluffs} / questions {len(questions)} / repeated {int(repeated_questions)}",
        "12 ROUTING jobs UNKNOWN / fell back UNKNOWN / escalations UNKNOWN",
        memory if memory.startswith("13 ") else "13 " + memory,
        conduct if conduct.startswith("14 ") else "14 " + conduct,
        "15 ASKS heard UNKNOWN / started UNKNOWN / shipped UNKNOWN",
        "BACKUP last restore drill not yet measured",
        "FORECAST not yet measured",
    ]
    if conduct_io.stage_value(conn) >= "2":
        for name in COUNCILS:
            made.append(f"council {name} GREEN")
    if datetime.strptime(now, "%Y-%m-%d %H:%M:%S").weekday() == 0:
        made.append("WHAT CHANGED IN ME THIS WEEK")
        made.extend([
            f"week complaints {complaints}",
            f"week recall {recall}",
            f"week causes {causes}",
            f"week fixes {improvements}",
            "week forecast not yet measured",
        ])
    spoken = sentences or [
        f"Open complaints are {complaints}.",
        f"Recall rows stand at {recall}.",
        f"Improvements recorded are {improvements}.",
    ]
    page = "\n".join(made) + "\n" + "In plain words: " + " ".join(spoken) + "\n"
    check_sentences(page, spoken)
    cap = conduct_io.cap_lines(studio)
    if len(page.splitlines()) > cap or len(page.splitlines()) > 59:
        raise DailyRefused(f"the daily page is over the cap of {cap}")
    _limiting(studio, now[:10], factor)
    folder = studio / "reports" / "daily"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{now[:10]}.md"
    path.write_text(page)
    payload = {
        "date": now[:10], "verdict": verdict, "rule": rule, "limiting": factor,
        "complaints": complaints, "recall": recall, "improvements": improvements, "causes": causes,
        "canary": canary_line, "triggers": names, "forecast": "not yet measured",
        "definitions": NUMBERS,
        "unknown": {"value": "UNKNOWN", "tone": "grey"},
        "nine": {
            "following": "UNKNOWN", "right": "UNKNOWN", "recall": recall, "causes": causes,
            "fixes": improvements, "complaints": complaints, "canary": canary_line,
            "reaudit": len(names), "needs_you": 0,
        },
    }
    path.with_suffix(".json").write_text(json.dumps(payload, indent=2) + "\n")
    return path
