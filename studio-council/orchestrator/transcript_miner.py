"""One job: flag transcript turns and write a ledger row only when the quote is real."""

import json
from pathlib import Path

from orchestrator.db import improve_io, mining_io
from orchestrator.db.ids import new_id
from orchestrator.fix_files import unified_diff
from orchestrator.ledger_writer import add as add_ledger
from orchestrator.night_turn import NightRefused, ask, cloud_call

ROOT = Path(__file__).resolve().parents[1]
PHRASES = ROOT / "control" / "correction_phrases.json"
CLOUD = "https://api.openai.com/v1/chat/completions"


def overlap(left: str, right: str) -> float:
    words = set(left.lower().split())
    if not words:
        return 0.0
    return len(words & set(right.lower().split())) / len(words)


def _phrases() -> list[str]:
    return json.loads(PHRASES.read_text())


def _flag(earlier: list, turn) -> tuple[str, str | None, str | None] | None:
    if turn["speaker"] == "owner":
        for phrase in _phrases():
            if phrase.lower() in turn["text"].lower():
                original = next((row for row in earlier if row["speaker"] == "owner" and phrase.lower() in row["text"].lower()), None)
                quote = phrase if phrase.lower() in turn["text"].lower() else None
                return ("correction phrase", None if original is None else original["id"], quote)
        for row in earlier:
            if row["speaker"] == "owner" and overlap(turn["text"], row["text"]) >= 0.80:
                quote = row["text"] if row["text"].lower() in turn["text"].lower() else None
                return ("repeated", row["id"], quote)
    if turn["speaker"] != "owner" and "?" in turn["text"]:
        for row in earlier:
            if row["speaker"] != "owner" and "?" in row["text"] and overlap(turn["text"], row["text"]) >= 0.85:
                return ("repeated question", row["id"], row["text"])
        folded = turn["text"].lower()
        if "are you actually" in folded or "is it doing" in folded:
            claimed = next((row for row in earlier if row["speaker"] != "owner" and ("under way" in row["text"].lower() or "on it" in row["text"].lower())), None)
            if claimed is not None:
                return ("status question", claimed["id"], None)
    if turn["speaker"] != "owner":
        opposite = "cloud first" if "local first" in turn["text"].lower() else "local first" if "cloud first" in turn["text"].lower() else ""
        if opposite:
            pair = next((row for row in earlier if opposite in row["text"].lower()), None)
            if pair is not None:
                return ("split", pair["id"], opposite)
    if turn["speaker"] != "owner" and turn["source_id"]:
        twins = [row for row in earlier if row["source_id"] == turn["source_id"] and row["speaker"] != "owner"]
        if twins:
            return ("two answers", twins[0]["id"], None)
    return None


def _ledger_and_case(conn, studio: Path, turn, quote: str, now: str) -> tuple[str, str]:
    ledger_id = add_ledger(conn, f"miner.{turn['id']}", quote, quote, turn["text"], "correction", turn["said_at"])
    case_id = "mine" + new_id().replace("-", "")[:12]
    target = "control/prompts/corrections.txt"
    path = studio / target
    path.parent.mkdir(parents=True, exist_ok=True)
    old = path.read_text() if path.is_file() else ""
    new = old + quote + "\n"
    diff = unified_diff(target, old, new)
    diff_path = studio / "control" / "diffs" / f"{case_id}.diff"
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text(diff)
    case_file = f"evals/cases/proposed/{case_id}.yaml"
    case_path = studio / case_file
    case_path.parent.mkdir(parents=True, exist_ok=True)
    case_path.write_text(
        f"description: {case_id}\nvars:\n  input: '{{}}'\nassert:\n  - type: contains\n    value: {json.dumps(quote)}\n"
    )
    improve_io.insert_case(
        conn, case_id=case_id, born_from=ledger_id, role="engineering", file=case_file,
        sha256=case_id, held_out=0, now=now,
    )
    improvement = improve_io.insert_improvement(conn, {
        "kind": "prompt", "target_path": target, "diff_path": str(diff_path.relative_to(studio)),
        "case_id": case_id, "proposer": "night",
    })
    mining_io.insert_correction(conn, new_id(), ledger_id, 1, 1, case_id, now)
    return ledger_id, improvement


def mine(conn, studio: Path, now: str, proxy: Path, seats: list[dict] | None = None) -> dict:
    if seats and any(seat.get("model") == "qwen3-8b" for seat in seats):
        raise ValueError("qwen3-8b is never the miner")
    if proxy is not None:
        try:
            cloud_call(proxy, CLOUD)
        except NightRefused:
            pass
        if seats:
            ask("mine the flagged turns", [seat for seat in seats if seat.get("model") != "qwen3-8b"], proxy)
    swept = 0
    for message in mining_io.inbox_without_quote(conn):
        if mining_io.quote_covers(conn, message["text"]):
            continue
        add_ledger(conn, f"missed.{message['message_id']}", message["text"], message["text"], message["text"], "fact", message["created_at"])
        swept += 1
    rows = mining_io.turns(conn)
    made = []
    for index, turn in enumerate(rows):
        found = _flag(rows[:index], turn)
        if found is None:
            continue
        trigger, original, quote = found
        moment = {
            "id": new_id(), "turn_id": turn["id"], "trigger": trigger, "original_turn_id": original,
            "quote": quote, "mined_at": now,
        }
        if quote and quote.lower() in turn["text"].lower():
            ledger_id, _improvement = _ledger_and_case(conn, studio, turn, quote, now)
            moment["ledger_id"] = ledger_id
            moment["case_id"] = mining_io.correction_case(conn, ledger_id)
        mining_io.insert_moment(conn, moment)
        made.append(moment)
    _families(conn, made)
    line = _line(conn, studio)
    day = studio / "reports" / "night" / now[:10]
    day.mkdir(parents=True, exist_ok=True)
    (day / "line13.txt").write_text(line + "\n")
    return {"moments": len(made), "swept": swept, "line": line}


def _families(conn, made: list[dict]) -> None:
    labelled = [row for row in made if row.get("quote")]
    for index, row in enumerate(labelled):
        for earlier in labelled[:index]:
            if overlap(row["quote"], earlier["quote"]) >= 0.50:
                mining_io.set_family(conn, row["id"], earlier["id"])
                break


def report(conn, studio: Path) -> dict:
    line = _line(conn, studio)
    red = line.endswith(" RED")
    return {"line": line, "red": red, "re_audit": red}


def _line(conn, studio: Path) -> str:
    counts = mining_io.memory_counts(conn)
    unlinked = _unlinked(conn, studio)
    def show(value) -> str:
        return "UNKNOWN" if value is None else str(value)
    line = (
        "13 MEMORY logged {logged} / replaced {replaced} / corrections {corrections}"
        " / came back {came_back} / two answers {two_answers}"
        " / rules with none of your words {rules_none} / stale {stale}"
        " / said-but-not-built {unlinked} / repeated {repeated} / ideas {ideas} / misses {misses}"
    ).format(
        **{key: value for key, value in counts.items() if key not in ("stale", "ideas_asked", "misses")},
        unlinked=unlinked, stale=show(counts["stale"]), ideas=show(counts["ideas_asked"]),
        misses=show(counts["misses"]),
    )
    if counts["came_back"] or counts["two_answers"] or counts["rules_none"]:
        return line + " RED"
    return line


def _unlinked(conn, studio: Path) -> int:
    from orchestrator.ledger_audit import unlinked
    return len(unlinked(conn, studio))
