"""One job: keep a trial that held its numbers, or revert the commit when it did not."""

from datetime import datetime, timedelta

from orchestrator.db import improve_io as io
from orchestrator.db.root_cause_io import insert_escalation
from orchestrator.fix_files import revert_commit
from orchestrator.improve import ProposalRefused, _transaction

METRICS = ("first_pass", "owner_right", "recall")


def settle(conn, improvement_id: str, root, *, now: str) -> dict:
    def work():
        return _settle(conn, improvement_id, root, now)
    return _transaction(conn, work)


def _settle(conn, improvement_id: str, root, now: str) -> dict:
    row = io.get_improvement(conn, improvement_id)
    if row is None or row["status"] != "trial":
        raise ProposalRefused("only a trial can be settled")
    uses = io.file_uses(conn, row["target_path"], row["trial_started_at"])
    if not _ready(row["trial_started_at"], uses, now):
        raise ProposalRefused("trial is not finished")
    start_day = row["trial_started_at"][:10]
    before_day = (datetime.strptime(start_day, "%Y-%m-%d") - timedelta(days=14)).strftime("%Y-%m-%d")
    end_day = (datetime.strptime(now[:10], "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
    before = io.metric_averages(conn, before_day, start_day)
    after = io.metric_averages(conn, start_day, end_day)
    drops = [f"{key} dropped {before[key] - after[key]:.0f}" for key in METRICS if after[key] < before[key] - 5]
    if drops:
        sha = revert_commit(root, row["commit_sha"])
        reason = "; ".join(drops)
        io.set_status(conn, improvement_id, "reverted", now=now, reason=reason, commit_sha=sha)
        if row["root_cause_id"] and io.reverted_count(conn, row["root_cause_id"]) >= 2:
            insert_escalation(conn, None, None, now)
        return {"status": "reverted", "commit_sha": sha, "reason": reason}
    io.set_status(conn, improvement_id, "kept", now=now, reason="not worse")
    if row["complaint_id"]:
        io.fix_complaint(conn, row["complaint_id"])
    return {"status": "kept"}


def _ready(started: str, uses: int, now: str) -> bool:
    if uses < 5:
        return False
    opened = datetime.strptime(started, "%Y-%m-%d %H:%M:%S")
    moment = datetime.strptime(now, "%Y-%m-%d %H:%M:%S")
    return moment >= opened + timedelta(days=7)
