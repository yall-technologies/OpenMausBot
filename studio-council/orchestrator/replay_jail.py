"""One job: run a replay check inside the engineering jail.

The jail is bubblewrap: no network, a cleared environment, and a write bind
only on the throwaway worktree. Host files are not mounted there.
"""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "control" / "replay_jail.json"
_BIND_CANDIDATES = ("/usr", "/lib", "/lib64", "/bin")


class JailDenial(Exception):
    pass


def load_config(path: Path = CONFIG) -> dict:
    data = json.loads(path.read_text())
    if data.get("profile") != "engineering":
        raise JailDenial("replay checks run in the engineering profile")
    if data.get("network") is not False:
        raise JailDenial("the engineering replay jail has no network")
    if not data.get("allowed_argv0"):
        raise JailDenial("the jail config names no allowed programs")
    return data


def validate_argv(root: Path, argv: list[str], config: dict) -> None:
    if len(argv) != 2 or not all(isinstance(part, str) and part for part in argv):
        raise JailDenial("a jailed check is one allowed program and one script inside the worktree")
    if argv[0] not in config["allowed_argv0"]:
        raise JailDenial(f"{argv[0]} is not allowed in the engineering jail")
    if argv[1].startswith("/") or ".." in Path(argv[1]).parts:
        raise JailDenial("the check script must stay inside the worktree")
    script = (root / argv[1]).resolve()
    if not script.is_relative_to(root.resolve()) or not script.is_file():
        raise JailDenial("the check script is not inside the worktree")


def run(root: Path, argv: list[str], *, config: dict | None = None) -> subprocess.CompletedProcess[str]:
    chosen = config or load_config()
    validate_argv(root, argv, chosen)
    if subprocess.call(["bwrap", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        raise JailDenial("bubblewrap is not installed; the engineering jail cannot run")
    command = ["bwrap", "--clearenv", "--unshare-net", "--unshare-pid", "--die-with-parent"]
    for mount in _BIND_CANDIDATES:
        if Path(mount).exists():
            command.extend(["--ro-bind", mount, mount])
    command.extend([
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",
        "--bind", str(root), chosen["bind"],
        "--chdir", chosen["bind"],
        "--setenv", "PATH", chosen["path"],
        "--setenv", "HOME", chosen["bind"],
        "--setenv", "TMPDIR", "/tmp",
        "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
        "--",
        *argv,
    ])
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=float(chosen["timeout_seconds"]),
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise JailDenial("jailed check timed out") from error
