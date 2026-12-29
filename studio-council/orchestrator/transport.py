"""Call bin/omb. A send id that already has a thread is not started again."""

import hashlib
import json
import os
import re
import signal
import subprocess
import time
from pathlib import Path

from orchestrator.db.database_file import database_file
from orchestrator.db.event_io import save_result
from orchestrator.db.lookup_send import lookup_send
from orchestrator.db.record_send import record_send

RUN_TIMEOUT = "45m"
PROCESS_TIMEOUT = 45 * 60 + 60
# MausBot's sendId rule (server/send-idempotency.ts).
SEND_ID = re.compile(r"^[A-Za-z0-9_-]{16,80}$")


def send_id(event_id: str) -> str:
    if SEND_ID.match(event_id):
        return event_id
    return "studio-" + hashlib.sha256(event_id.encode()).hexdigest()[:40]


class TransportError(RuntimeError):
    def __init__(self, code: int, stderr: str, thread_id: str | None = None):
        self.code = code
        self.thread_id = thread_id
        self.stderr = stderr[-4000:]
        super().__init__(f"omb exit {code}")


def run_process(argv: list[str], timeout: float, stop=None) -> subprocess.CompletedProcess:
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    deadline = None if timeout is None else time.monotonic() + timeout
    while True:
        try:
            stdout, stderr = proc.communicate(timeout=0.1)
            return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)
        except subprocess.TimeoutExpired:
            pass
        if stop is not None and stop.is_set():
            _end(proc, signal.SIGTERM)
            try:
                _stdout, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                _end(proc, signal.SIGKILL)
                _stdout, stderr = proc.communicate()
            raise TransportError(1, stderr or "stopped")
        if deadline is not None and time.monotonic() > deadline:
            _end(proc, signal.SIGKILL)
            proc.communicate()
            raise subprocess.TimeoutExpired(argv, timeout)


def _end(proc: subprocess.Popen, signum: int) -> None:
    try:
        os.killpg(proc.pid, signum)
    except ProcessLookupError:
        return


def send(conn, event: dict, *, bin_path, message_file, bot: str, timeout: float, finished_at: str, runner=None, stop=None) -> str:
    if event.get("thread_id"):
        return event["thread_id"]
    stored = lookup_send(conn, event["id"])
    if stored:
        return stored
    chosen = event.get("payload_path") or message_file
    if not chosen:
        raise TransportError(1, "event has no payload")
    path = Path(chosen).resolve()
    program = Path(bin_path).resolve()
    if not path.is_file():
        raise TransportError(1, "message file is missing")
    if not program.is_file():
        raise TransportError(1, "omb binary is missing")
    argv = run_argv(program, event.get("target_bot") or bot, path, event)
    completed = _invoke(argv, timeout, runner, stop)
    result = _result(completed.stdout)
    thread_id = _thread_id(result)
    _store_reply(conn, event, result, thread_id)
    record_send(conn, event["id"], thread_id, completed.returncode, completed.stderr or "", finished_at)
    return thread_id


def _store_reply(conn, event: dict, result: dict, thread_id: str) -> None:
    database = database_file(conn)
    if not database:
        return
    reply = result.get("reply")
    text = reply.get("text", "") if isinstance(reply, dict) else reply if isinstance(reply, str) else ""
    folder = Path(database).parent / "results"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{send_id(event['id'])}.json"
    path.write_text(json.dumps({"event": event["id"], "thread_id": thread_id, "reply": text, "ok": result.get("ok", True)}))
    save_result(conn, event["id"], str(path))


def run_argv(program, bot: str, message_file, event: dict) -> list[str]:
    title = f"{event.get('workspace') or 'studio'} {event.get('milestone') or 'item'} {event.get('kind') or 'turn'}"
    return [
        str(program), "run", bot, "--message-file", str(message_file), "--task", "new", "--title", title,
        "--send-id", send_id(event["id"]), "--wait", "job", "--on-input", "exit", "--timeout", RUN_TIMEOUT, "--json",
    ]


def continue_argv(program, bot: str, message_file, task_id: str) -> list[str]:
    return [str(program), "run", bot, "--message-file", str(message_file), "--task", task_id]


def events_argv(program) -> list[str]:
    return [str(program), "events", "--kind", "message"]


def pause_argv(program) -> list[str]:
    return [str(program), "bots", "pause", "--all"]


def resume_argv(program) -> list[str]:
    return [str(program), "bots", "resume", "--all"]


def interrupt_argv(program, thread_id: str) -> list[str]:
    return [str(program), "interrupt", "--thread", thread_id, "--tree"]


def apply_argv(program, team: str, *, check: bool = False) -> list[str]:
    argv = [str(program), "team", "apply", team]
    if check:
        argv.append("--check")
    return argv


def doctor_argv(program) -> list[str]:
    return [str(program), "doctor", "--json"]


def status_argv(program) -> list[str]:
    return [str(program), "status", "--json"]


def read_events(bin_path, timeout: float, runner=None) -> list[dict]:
    program = Path(bin_path)
    if not program.is_file():
        raise TransportError(1, "omb binary is missing")
    completed = _invoke([str(program), "events", "--kind", "message"], timeout, runner, None)
    rows = []
    for line in (completed.stdout or "").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _invoke(argv, timeout, runner, stop):
    try:
        completed = (runner or run_process)(argv, timeout) if runner is not None else run_process(argv, timeout, stop)
    except subprocess.TimeoutExpired as exc:
        raise TransportError(4, "timed out") from exc
    if completed.returncode != 0:
        try:
            thread_id = _thread_id(_result(completed.stdout))
        except TransportError:
            thread_id = None
        raise TransportError(completed.returncode, _reason(completed), thread_id)
    return completed


def _reason(completed: subprocess.CompletedProcess) -> str:
    try:
        body = json.loads(completed.stdout or "")
    except json.JSONDecodeError:
        body = None
    if isinstance(body, dict):
        job = body.get("job") if isinstance(body.get("job"), dict) else {}
        said = body.get("error") or body.get("reason") or job.get("reason") or body.get("status")
        if said:
            return str(said)
    return completed.stderr or ""


def _result(stdout: str) -> dict:
    try:
        body = json.loads(stdout)
    except (json.JSONDecodeError, TypeError) as exc:
        raise TransportError(1, "omb returned no thread id") from exc
    if not isinstance(body, dict):
        raise TransportError(1, "omb returned no thread id")
    return body


def _thread_id(body: dict) -> str:
    thread_id = body.get("threadId") or body.get("thread_id")
    if not thread_id:
        raise TransportError(1, "omb returned no thread id")
    return thread_id
