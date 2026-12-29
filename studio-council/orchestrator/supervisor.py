"""Start the council proxy, the daemon and Mission Control together."""

import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from orchestrator.cloud_seats import KEY_ENV, SHARED_KEY_ENV, SHARED_KEY_SWITCH, missing_model_keys
from orchestrator.db.connect import connect
from orchestrator.db.mission_io import is_paused
from orchestrator.paths import ROOT
from orchestrator.studio_home import migrate, proxy_key, tracker


def probe(port: int) -> dict:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as response:
            return json.load(response)
    except (urllib.error.URLError, OSError, json.JSONDecodeError):
        return {"ok": False, "error": f"nothing answers on 127.0.0.1:{port}"}


def mausbot_status(omb: Path, env: dict[str, str]) -> dict:
    try:
        done = subprocess.run([str(omb), "status", "--json"], env=env, capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": type(exc).__name__}
    if done.returncode == 0:
        return {"ok": True}
    try:
        error = json.loads(done.stdout).get("error")
    except (json.JSONDecodeError, AttributeError):
        error = None
    return {"ok": False, "error": str(error or done.stderr.strip()[-300:] or f"exit {done.returncode}")}


def commands(folder: Path, omb: Path, proxy_port: int, mission_port: int) -> dict[str, list[str]]:
    db = str(tracker(folder))
    python = sys.executable
    return {
        "proxy": [python, str(ROOT / "bin" / "council_proxy.py"), "--port", str(proxy_port), "--db", db,
                  "--log", str(folder / "logs" / "turns.jsonl"), "--no-migrate"],
        "daemon": [python, "-m", "orchestrator.studio_daemon", "--db", db, "--omb", str(omb), "--loop", "--no-migrate"],
        "mission": [python, str(ROOT / "bin" / "mission_control"), "--db", db, "--port", str(mission_port), "--no-migrate"],
    }


def child_env(base: dict[str, str], name: str) -> dict[str, str]:
    if name == "proxy":
        return dict(base)
    hidden = {*KEY_ENV.values(), SHARED_KEY_ENV, SHARED_KEY_SWITCH, "OLLAMA_KEY_HANDS", "STUDIO_PROXY_KEY"}
    return {key: value for key, value in base.items() if key not in hidden}


def health(processes: dict[str, subprocess.Popen], db: Path, proxy_port: int, mission_port: int) -> dict[str, dict]:
    report = {}
    for name, process in processes.items():
        if process.poll() is not None:
            report[name] = {"ok": False, "error": f"exited with {process.returncode}"}
        elif name == "proxy":
            report[name] = probe(proxy_port)
        elif name == "mission":
            report[name] = probe(mission_port)
        else:
            conn = connect(db)
            try:
                report[name] = {"ok": True, "paused": is_paused(conn)}
            finally:
                conn.close()
    return report


def describe(name: str, state: dict) -> str:
    if state.get("ok"):
        extra = " (paused)" if state.get("paused") else ""
        return f"{name}: healthy{extra}"
    if state.get("missing"):
        return f"{name}: unhealthy, missing {', '.join(state['missing'])}"
    return f"{name}: unhealthy, {state.get('error', 'unknown')}"


def stop_all(processes: dict[str, subprocess.Popen]) -> None:
    for process in processes.values():
        if process.poll() is None:
            process.terminate()
    for process in processes.values():
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def run(folder: Path, omb: Path, proxy_port: int, mission_port: int, env: dict[str, str], wait: float = 20) -> int:
    db = tracker(folder)
    migrate(db)
    logs = folder / "logs"
    logs.mkdir(exist_ok=True)
    env = {**env, "STUDIO_PROXY_KEY": proxy_key(folder), "PYTHONUNBUFFERED": "1"}
    if missing_model_keys(env) and env.get(SHARED_KEY_ENV) and env.get(SHARED_KEY_SWITCH) != "1":
        print(f"{SHARED_KEY_ENV} is set but unused; pass --shared-ollama-key to use it for seats without their own key.", flush=True)
    processes: dict[str, subprocess.Popen] = {}
    handles = []
    done = threading.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, lambda *_args: done.set())
    try:
        for name, argv in commands(folder, omb, proxy_port, mission_port).items():
            handle = (logs / f"{name}.log").open("a")
            handles.append(handle)
            processes[name] = subprocess.Popen(argv, cwd=ROOT, env=child_env(env, name), stdout=handle, stderr=subprocess.STDOUT,
                                               stdin=subprocess.DEVNULL, start_new_session=True)
        deadline = time.monotonic() + wait
        while time.monotonic() < deadline and not done.is_set():
            if any(process.poll() is not None for process in processes.values()):
                break
            if "service" in probe(proxy_port) and "service" in probe(mission_port):
                break
            time.sleep(0.2)
        time.sleep(0.5)
        report = health(processes, db, proxy_port, mission_port)
        report["mausbot"] = mausbot_status(omb, child_env(env, "daemon"))
        for name, state in report.items():
            print(describe(name, state), flush=True)
        print(f"proxy http://127.0.0.1:{proxy_port}/v1  mission control http://127.0.0.1:{mission_port}  data {folder}", flush=True)
        if any(process.poll() is not None for process in processes.values()):
            print(f"a service stopped at start; see {logs}", flush=True)
            return 1
        while not done.wait(1):
            dead = [name for name, process in processes.items() if process.poll() is not None]
            if dead:
                print(f"{', '.join(dead)} stopped; see {logs}", flush=True)
                return 1
        return 0
    finally:
        stop_all(processes)
        for handle in handles:
            handle.close()


def omb_env(port: int | None, omb_dir: Path) -> dict[str, str]:
    env = {**os.environ, "OMB_DIR": str(omb_dir)}
    if port:
        env["OMB_PORT"] = str(port)
    return env
