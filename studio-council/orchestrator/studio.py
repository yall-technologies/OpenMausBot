"""The studio service: one database, the inbox, schedules, and loops."""

import json
import threading
from datetime import datetime
from pathlib import Path

from orchestrator.context_export import export_bytes
from orchestrator.context_import import import_bytes
from orchestrator.context_store import next_brief, store_decision
from orchestrator.db.apply_migrations import apply_migrations
from orchestrator.db.control_store import ControlStore
from orchestrator.db.ids import new_id
from orchestrator.db.inbox_store import InboxStore
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.db.loop_store import LoopStore
from orchestrator.db.preview_store import Preview
from orchestrator.db.save_work_order import save_work_order
from orchestrator.db.schedule_store import ScheduleStore
from orchestrator.db.unit import Unit, open_db
from orchestrator.idle_watch import idle_watch
from orchestrator.intake_flow import file_due_asks, ingest
from orchestrator.loop_runner import load_loops, propose, report, run_due, run_one, watch
from orchestrator.readback import reaction_to_test, read_back
from orchestrator.scheduler import fire_due, parse_schedule
from orchestrator.app_gate import gate as gate_app
from orchestrator.db.quality_store import nights, save_counts, sign_template
from orchestrator.dep_exists import missing as missing_deps
from orchestrator.design_gate import record as record_design
from orchestrator.host_map import CookieJar, rewrite
from orchestrator.miniapp_registry import folder_mismatches, load as load_registry, surfaces
from orchestrator.policy_gen import generate as generate_policy
from orchestrator.quality_baseline import check_baseline, file_splits, write_baseline
from orchestrator.quality_gate import run_quality
from orchestrator.error_budget import allow_merge, record_probes
from orchestrator.inspector import judge
from orchestrator.lanes import claim as claim_lane_row
from orchestrator.readiness import record as record_readiness
from orchestrator.routines import describe, run_weekly, weekly_due
from orchestrator.reference_brief import engineering_brief
from orchestrator.staged_release import run_release
from orchestrator.work_order import validate
from orchestrator.workspace import create_worktree
from orchestrator.workspace_guard import guard

ROOT = Path(__file__).resolve().parents[1]


class Studio:
    def __init__(self, unit: Unit, db_path: Path, horse: Path, worktrees: Path, loop_rows: list[dict], profile_text: str, context_root: Path):
        self.unit = unit
        self.db_path = db_path
        self.horse = horse
        self.worktrees = worktrees
        self.loop_rows = loop_rows
        self.profile_text = profile_text
        self.context_root = context_root
        self.lock = threading.Lock()
        self.inbox = InboxStore(unit)
        self.schedules = ScheduleStore(unit)
        self.control = ControlStore(unit)
        self.loops = LoopStore(unit)

    @classmethod
    def open(cls, db_path: Path, horse: Path, worktrees: Path, loops_path: Path, profile_path: Path, context_root: Path, terms_path: Path | None = None) -> "Studio":
        db_path.parent.mkdir(parents=True, exist_ok=True)
        worktrees.mkdir(parents=True, exist_ok=True)
        context_root.mkdir(parents=True, exist_ok=True)
        conn = open_db(db_path)
        apply_migrations(conn, ROOT / "db" / "migrations")
        studio = cls(Unit(conn), db_path, horse, worktrees, load_loops(loops_path), profile_path.read_text(), context_root)
        if terms_path and terms_path.exists():
            studio.control.load_terms(json.loads(terms_path.read_text()))
        return studio

    def message(self, message: dict, now: str | None = None, timeout_seconds: int = 1800) -> dict:
        stamp = now or datetime.now().isoformat(timespec="seconds")
        return ingest(self, message, stamp, self.profile_text, self.control.terms(), timeout_seconds)

    def register_workspace(self, slug: str, title: str, summary: str, now: str, with_worktree: bool) -> str:
        with self.unit.transaction():
            if with_worktree:
                return create_worktree(self.control, slug, title, summary, self.horse, self.worktrees, now)
            path = self.worktrees / slug
            branch = f"app/{slug}"
            insert_workspace(self.control.conn, slug, title, summary, str(path), branch, now)
            return branch

    def add_schedule(self, what: str, workspace: str | None, who: str, now: datetime) -> dict:
        parsed = parse_schedule(what, now)
        row_id = new_id()
        with self.unit.transaction():
            self.schedules.add(row_id, workspace, what, parsed["when_iso"], parsed["cron"], who, parsed["kind"], parsed["state"])
            if parsed["state"] == "reported" and parsed["reason"]:
                self.inbox.post(new_id(), "andy", parsed["reason"], "schedule_report", now.isoformat(timespec="seconds"), None)
        return {"id": row_id, **parsed}

    def tick(self, now: datetime, usage_short: bool = False) -> dict:
        with self.unit.transaction():
            fired = fire_due(self, now)
            filed = file_due_asks(self, now.isoformat(timespec="seconds"))
        ran = run_due(self, now, usage_short)
        weekly = run_weekly(self, now.isoformat(timespec="seconds")) if weekly_due(now) else None
        return {"fired": fired, "filed": filed, "loops": ran, "weekly": weekly}

    def routine_list(self) -> list[dict]:
        return [describe()]

    def weekly_upkeep(self, at: str) -> dict:
        return run_weekly(self, at)

    def loop_cost(self) -> list[dict]:
        from orchestrator.db.routine_store import cost_rows
        return cost_rows(self.unit.conn)

    def checkoff(self, item_id: str, proof_ref: str, proof_by: str, worker: str) -> None:
        self.inbox.complete(item_id, proof_ref, proof_by, worker)

    def record_event(self, kind: str, now: str, workspace: str | None = None) -> str:
        row_id = new_id()
        with self.unit.transaction():
            self.control.add_event(row_id, workspace, kind, now)
        return row_id

    def record_gate(self, workspace: str, command: str, exit_code: int, output_path: str, now: str) -> str:
        with self.unit.transaction():
            existing = self.control.milestones(workspace)
            milestone = existing[-1]["id"] if existing else new_id()
            if not existing:
                self.control.add_milestone(milestone, workspace, 1, "Gate")
            row_id = new_id()
            self.control.add_gate_run(row_id, milestone, command, exit_code, output_path, now)
        return row_id

    def pause_all(self) -> None:
        with self.unit.transaction():
            self.control.set_control("paused", "1")

    def idle(self, now: str) -> bool:
        with self.unit.transaction():
            return idle_watch(self, now)

    def run_guard(self, projects: Path, known_file: Path, now: str) -> dict:
        with self.unit.transaction():
            return guard(self, projects, known_file, now)

    def loop_proposal(self, loop_id: str) -> str:
        return propose(self, loop_id)

    def hand_run(self, loop_id: str, now: datetime) -> dict:
        loop = next(row for row in self.loop_rows if row["id"] == loop_id)
        with self.unit.transaction():
            return run_one(self, loop, now, by_hand=1)

    def loop_report(self, now: datetime) -> str:
        return report(self, now)

    def watch_items(self, loop_id: str, items: list[dict], now: str) -> list[str]:
        with self.unit.transaction():
            return watch(self, loop_id, items, now)

    def save_decision(self, user: str, decision: dict) -> str:
        return str(store_decision(self.context_root, user, decision))

    def brief(self, user: str, project: str) -> str:
        return next_brief(self.context_root, user, project)

    def copy_context(self, dest: Path) -> None:
        import_bytes(dest, export_bytes(self.context_root))

    def read_back(self, idea: str, journeys: list[str]) -> dict:
        page = read_back(idea, journeys)
        sections = []
        for journey, _link in page["mocks"].items():
            sections.append(
                f"<section id='{journey}'><h2>{journey}</h2>"
                f"<form method='post' action='/api/readback/reaction'>"
                f"<input type='hidden' name='journey' value='{journey}'>"
                f"<label for='note-{journey}'>What should this journey do?</label>"
                f"<input id='note-{journey}' name='answer' required>"
                f"<button type='submit'>Save {journey}</button></form></section>"
            )
        question = f"<p>{page['question']}</p>" if page["question"] else ""
        html = (
            "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>Read-back</title></head>"
            f"<body><main><h1>Here is the idea</h1><p>{page['said']}</p>{question}{''.join(sections)}</main></body></html>"
        )
        return {"question": page["question"], "html": html, "journeys": journeys}

    def save_work_order(self, order: dict, now: str) -> str:
        from orchestrator.db.inbox_store import InboxError
        errors = validate(order)
        if errors:
            raise InboxError(400, "; ".join(errors))
        row_id = new_id()
        with self.unit.transaction():
            save_work_order(self.unit.conn, row_id, order, now)
        return row_id

    def open_preview(self, journeys: list[str], mock_approved: bool) -> dict:
        with self.unit.transaction():
            preview_id = Preview(self.unit).open(journeys, mock_approved)
        return Preview(self.unit).state(preview_id)

    def react_preview(self, preview_id: str, journey: str, answer: str, note: str | None) -> dict:
        with self.unit.transaction():
            state = Preview(self.unit).react(preview_id, journey, answer, note)
            if answer != "yes":
                self.inbox.file_item(new_id(), "task", note or journey, None, [preview_id])
            return state

    def release(self, commands: dict, health_url: str, at: str) -> dict:
        return run_release(self.unit.conn, commands, health_url, self.horse, at)

    def inspect_pack(self, pack: dict, signed_by: str, at: str) -> dict:
        return judge(self.unit.conn, pack, self.context_root, signed_by, at)

    def claim_lane(self, slug: str, at: str) -> dict:
        return claim_lane_row(self.unit.conn, slug, at)

    def record_budget(self, codes: list[int], at: str) -> None:
        record_probes(self.unit.conn, codes, at)

    def merge_allowed(self, kind: str, override_words: str | None, at: str) -> bool:
        return allow_merge(self.unit.conn, kind, override_words, at)

    def readiness(self, log_path: Path, at: str) -> list[str]:
        return record_readiness(self.unit.conn, log_path, at)

    def engineering(self, goal: str, root: Path, at: str) -> dict:
        return engineering_brief(self.unit.conn, goal, root, at)

    def design(self, root: Path, at: str) -> list[str]:
        return record_design(self.unit.conn, root, at)

    def quality(self, root: Path, changed: list[str] | None) -> dict:
        return run_quality(root, changed)

    def quality_night(self, root: Path, night: str) -> dict:
        counts = run_quality(root, None)["counts"]
        with self.unit.transaction():
            save_counts(self.unit.conn, night, counts)
        found = nights(self.unit.conn)
        last = found[1]["counts"] if len(found) > 1 else None
        return {"tonight": counts, "last_night": last}

    def baseline(self, root: Path, mode: str, accepted: dict | None) -> dict:
        if mode == "write":
            return {"path": str(write_baseline(root))}
        return check_baseline(root, accepted, rewrite=True)

    def plan_splits(self, root: Path, at: str) -> list[str]:
        return file_splits(self, root, at)

    def check_commit(self, diff: str, root: Path, lock: Path, env_path: Path) -> list[str]:
        return missing_deps(diff, root, lock, self.unit.conn, env_path)

    def registry_check(self, path: Path, root: Path) -> dict:
        rows = load_registry(path)
        return {"surfaces": surfaces(rows), "mismatches": folder_mismatches(root, rows)}

    def host_rewrite(self, host: str, path: Path, jar: CookieJar | None = None) -> dict:
        rows = load_registry(path)
        routed = rewrite(host, rows)
        if jar is not None:
            routed["signed_in"] = jar.signed_in(host)
        return routed

    def sign_seat(self, seat: str, at: str) -> None:
        with self.unit.transaction():
            sign_template(self.unit.conn, seat, at)

    def policy(self, spec: dict, dest: Path) -> dict:
        return generate_policy(self.unit.conn, spec, dest)

    def app_problems(self, root: Path, plan: dict) -> list[str]:
        return gate_app(root, plan)

    def save_reaction(self, journey: str, answer: str) -> str:
        folder = self.context_root / "acceptance"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"test_{''.join(ch for ch in journey.lower() if ch.isalnum())}.py"
        target.write_text(reaction_to_test(journey, answer))
        return target.read_text()
