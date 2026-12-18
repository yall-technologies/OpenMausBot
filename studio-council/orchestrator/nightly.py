"""One job: run the night stages and resume the one a crash left claimed."""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from orchestrator import canary
from orchestrator.bot_route import COUNCILS
from orchestrator.day_pack import write_packs
from orchestrator.db import improve_io, night_io
from orchestrator.db.unit import copy_db, open_db, ping_db
from orchestrator.distill_export import write_pairs
from orchestrator.memory_review import recheck
from orchestrator.night_house import run as housekeeping
from orchestrator.night_turn import CLOUD, NightRefused, ask, cloud_call, keep, seats_from
from orchestrator.root_cause import classify

ROOT = Path(__file__).resolve().parents[1]
COUNCIL = ROOT / "control" / "night_council.json"


class NightCrashed(Exception):
    def __init__(self, step: int):
        self.step = step
        super().__init__(str(step))


def window(now: str) -> str:
    moment = datetime.strptime(now, "%Y-%m-%d %H:%M:%S")
    seconds = moment.hour * 3600 + moment.minute * 60 + moment.second
    if seconds < 3600:
        raise NightRefused("night run starts at 01:00")
    if seconds > 6 * 3600 + 30 * 60:
        raise NightRefused("the report is out by 06:30")
    if seconds >= 6 * 3600:
        return "report"
    return "run"


def guard(path: Path, studio: Path, tracker: Path) -> Path:
    resolved = path.resolve()
    if "HorseGPT" in resolved.parts:
        raise NightRefused("the night run never touches HorseGPT")
    studio_root = studio.resolve()
    tracker_path = tracker.resolve()
    if resolved == tracker_path or resolved == studio_root or studio_root in resolved.parents:
        return resolved
    raise NightRefused("the night run writes only inside the studio and tracker.db")


def load_council(studio: Path) -> dict:
    local = studio / "control" / "night_council.json"
    return json.loads((local if local.is_file() else COUNCIL).read_text())


def load_plan(models: list[str], available_mb: int, per_model_mb: dict[str, int]) -> list[list[str]]:
    if sum(per_model_mb[name] for name in models) <= available_mb:
        return [list(models)]
    return [[name] for name in models]


def mem_available() -> int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0


def _log(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(line + "\n")


def _blocked(conn, now: str) -> bool:
    return night_io.queued_build(conn) is not None or night_io.owner_message_since(conn, now) is not None


def _write_report(conn, studio: Path, tracker: Path, now: str, canary_result: dict | None) -> Path:
    from reports.daily import write
    path = write(conn, studio, now, canary_result)
    guard(path, studio, tracker)
    return path


def _turns(conn, studio, tracker, now, seats, proxy, night_log, whole: bool) -> int:
    day = studio / "reports" / "night" / now[:10]
    dropped = 0
    if whole:
        packs = [path.read_text() for path in sorted((day / "turns").glob("*.json"))]
        reply = ask("\n".join(packs), seats, proxy)
        kept = keep(reply, "\n".join(path.read_text() for path in (day).glob("*.md")))
        dropped = kept["dropped"]
        guard(day / "whole.json", studio, tracker).write_text(json.dumps(kept))
    else:
        turn_dir = guard(day / "turns", studio, tracker)
        turn_dir.mkdir(parents=True, exist_ok=True)
        for role in COUNCILS:
            pack = (day / f"{role}.md").read_text()
            kept = keep(ask(pack, seats, proxy), pack)
            dropped += kept["dropped"]
            guard(turn_dir / f"{role}.json", studio, tracker).write_text(json.dumps(kept))
    _log(night_log, f"dropped {dropped}")
    return dropped


def _fixes(conn, studio, now: str) -> list[str]:
    day = studio / "reports" / "night" / now[:10]
    proposals = []
    for path in sorted((day / "turns").glob("*.json")):
        proposals.extend(json.loads(path.read_text()).get("proposals") or [])
    whole = day / "whole.json"
    if whole.is_file():
        proposals.extend(json.loads(whole.read_text()).get("proposals") or [])
    ordered = _rank(proposals, night_io.complaint_times(conn))
    made = []
    for proposal in ordered:
        improvement = _enter(conn, studio, proposal)
        if improvement:
            made.append(improvement)
    return made


def _rank(proposals: list[dict], times: dict[str, int]) -> list[dict]:
    def key(proposal: dict) -> tuple:
        said = times.get(proposal.get("complaint_id") or "", 0)
        return (-(1 if said >= 2 else 0), -said, -len(proposal.get("evidence_ids") or []))
    return sorted(proposals, key=key)


def _enter(conn, studio: Path, proposal: dict) -> str | None:
    case_id = proposal.get("case_id") or ""
    target = proposal.get("target_path") or ""
    diff_rel = proposal.get("diff_path") or ""
    if not target.startswith("control/") or improve_io.case_by_id(conn, case_id) is None:
        return None
    diff_path = (studio / diff_rel).resolve()
    control = (studio / "control").resolve()
    if control not in diff_path.parents or not diff_path.is_file():
        return None
    return improve_io.insert_improvement(conn, {
        "complaint_id": proposal.get("complaint_id"),
        "kind": proposal.get("kind") or "tool",
        "target_path": target,
        "diff_path": str(diff_path.relative_to(studio)),
        "case_id": case_id,
        "proposer": "night",
    })


def run(conn, studio: Path, tracker: Path, now: str, *, crash_after: int | None = None,
        per_model_mb: dict | None = None, canary_name: str | None = None) -> dict:
    os.environ["STUDIO_OFFLINE"] = "1"
    phase = window(now)
    day = studio / "reports" / "night" / now[:10]
    guard(day, studio, tracker).mkdir(parents=True, exist_ok=True)
    proxy = day / "proxy.log"
    night_log = day / "night.log"
    attempt = datetime.strptime(now, "%Y-%m-%d %H:%M:%S").timetuple().tm_yday
    night_io.ensure_night(conn, str(studio / "workspaces" / "nightrun"), "night-run", now)
    recheck(conn, now)
    conn.commit()
    try:
        cloud_call(proxy, CLOUD)
    except NightRefused:
        pass
    if phase == "report":
        page = _write_report(conn, studio, tracker, now, _saved_canary(day))
        return {"stopped": True, "report": str(page)}
    config = load_council(studio)
    models = [seat["model"] for seat in seats_from(config)]
    sizes = per_model_mb or {name: 0 for name in models}
    plan = load_plan(models, mem_available(), sizes)
    _log(night_log, "one at a time" if len(plan) > 1 else "loaded together")
    canary_result = _saved_canary(day)
    steps = (
        (1, lambda: _canary(conn, studio, tracker, now, day, canary_name)),
        (2, lambda: write_packs(conn, day, lambda path: guard(path, studio, tracker))),
        (3, lambda: _causes(conn, now)),
        (4, lambda: _turns(conn, studio, tracker, now, seats_from(config), proxy, night_log, False)),
        (5, lambda: _turns(conn, studio, tracker, now, seats_from(config), proxy, night_log, True)),
        (9, lambda: _mine(conn, studio, now, day, proxy, seats_from(config))),
        (6, lambda: _fixes(conn, studio, now)),
        (7, lambda: housekeeping(conn, studio, tracker, now, lambda path: guard(path, studio, tracker), lambda line: _log(night_log, line))),
        (10, lambda: _steward(conn, studio, now, night_log)),
        (8, lambda: _write_report(conn, studio, tracker, now, _saved_canary(day))),
    )
    for step, work in steps:
        if window(now) != "run":
            break
        row = night_io.stage_row(conn, attempt, step)
        if row is not None and row["state"] == "done":
            continue
        if step in (4, 5) and _blocked(conn, now):
            _log(night_log, "paused before model call")
            return {"paused": True, "stage": step}
        night_io.claim_stage(conn, attempt, step, now)
        conn.commit()
        if crash_after == step:
            raise NightCrashed(step)
        result = work()
        if step == 1:
            canary_result = result
        night_io.finish_stage(conn, attempt, step, now, str(day))
        conn.commit()
    page = _write_report(conn, studio, tracker, now, canary_result)
    return {"paused": False, "report": str(page), "canary": canary_result}


def _saved_canary(day: Path) -> dict | None:
    path = day / "canary.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text())


def _canary(conn, studio, tracker, now, day, name) -> dict:
    result = canary.run_case(conn, studio, now, name)
    guard(day / "canary.json", studio, tracker).write_text(json.dumps(result))
    return result


def _steward(conn, studio: Path, now: str, night_log: Path) -> dict:
    from orchestrator.doc_steward import run as steward
    from orchestrator.ledger_audit import audit
    from orchestrator.memory_steward import run as memory
    from orchestrator.principle_suite import score
    from orchestrator.rule_provenance import run as provenance
    _log(night_log, memory(conn, now))
    _log(night_log, provenance(conn, "nightly"))
    _log(night_log, audit(conn, studio, now)["line"])
    _log(night_log, score()["line"])
    result = steward(conn, studio, now)
    _log(night_log, f"doc_steward office folded {result['folded']}")
    return result


def _mine(conn, studio: Path, now: str, day: Path, proxy: Path, seats: list[dict]) -> dict:
    from orchestrator.reflective import propose_for_role
    from orchestrator.transcript_miner import mine
    mined = mine(conn, studio, now, proxy, seats)
    for role in COUNCILS:
        propose_for_role(conn, studio, role, now)
    return mined


def _causes(conn, now: str) -> int:
    refs = night_io.untagged(conn)
    for ref in refs:
        classify(conn, ref, night=True, now=now)
    return len(refs)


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="orchestrator.nightly")
    parser.add_argument("--db", required=True)
    parser.add_argument("--dest", required=True)
    parser.add_argument("--forecast", required=True)
    parser.add_argument("--actual", required=True)
    parser.add_argument("--pair", action="append", default=[])
    args = parser.parse_args(argv)
    pairs = []
    for item in args.pair:
        prompt, _sep, completion = item.partition("=")
        if not prompt or not completion:
            print("a pair is prompt=completion", file=sys.stderr)
            return 2
        pairs.append({"prompt": prompt, "completion": completion})
    if not pairs:
        print("a night needs a pair", file=sys.stderr)
        return 2
    result = run_night(Path(args.db), Path(args.dest), pairs, args.forecast, args.actual)
    sys.stdout.write(result["note"])
    return 0 if result["pairs"] >= 1 and result["restored"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
