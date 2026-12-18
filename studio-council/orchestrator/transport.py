"""Call bin/omb. A send id that already has a thread is not started again."""

import json
import subprocess
import time
from pathlib import Path

from orchestrator.db.lookup_send import lookup_send
from orchestrator.db.record_send import record_send


class TransportError(RuntimeError):
    def __init__(self, code: int, stderr: str):
        self.code = code
        self.stderr = stderr[-4000:]
        super().__init__(f"omb exit {code}")


def run_process(argv: list[str], timeout: float, stop=None) -> subprocess.CompletedProcess:
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    deadline = None if timeout is None else time.monotonic() + timeout
    while proc.poll() is None:
        if stop is not None and stop.is_set():
            proc.terminate()
            stdout, stderr = proc.communicate(timeout=5)
            raise TransportError(1, stderr or "stopped")
        if deadline is not None and time.monotonic() > deadline:
            proc.kill()
            proc.communicate()
            raise subprocess.TimeoutExpired(argv, timeout)
        if stop is not None:
            stop.wait(0.05)
        else:
            time.sleep(0.05)
    stdout, stderr = proc.communicate()
    return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)


def send(conn, event: dict, *, bin_path, message_file, bot: str, timeout: float, finished_at: str, runner=None, stop=None) -> str:
    if event.get("thread_id"):
        return event["thread_id"]
    stored = lookup_send(conn, event["id"])
    if stored:
        return stored
    path = Path(message_file)
    program = Path(bin_path)
    if not path.is_file():
        raise TransportError(1, "message file is missing")
    if not program.is_file():
        raise TransportError(1, "omb binary is missing")
    argv = run_argv(program, bot, path, event)
    completed = _invoke(argv, timeout, runner, stop)
    thread_id = _thread_id(completed.stdout)
    record_send(conn, event["id"], thread_id, completed.returncode, completed.stderr or "", finished_at)
    return thread_id


def run_argv(program, bot: str, message_file, event: dict) -> list[str]:
    title = f"{event.get('workspace') or 'studio'} {event.get('milestone') or 'item'} {event.get('kind') or 'turn'}"
    return [
        str(program), "run", bot, "--message-file", str(message_file), "--task", "new", "--title", title,
        "--send-id", event["id"], "--wait", "job", "--on-input", "exit", "--timeout", "45m", "--json",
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
        raise TransportError(completed.returncode, completed.stderr or "")
    return completed


def _thread_id(stdout: str) -> str:
    try:
        thread_id = json.loads(stdout)["thread_id"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise TransportError(1, "omb returned no thread id") from exc
    if not thread_id:
        raise TransportError(1, "omb returned an empty thread id")
    return thread_id
