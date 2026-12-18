"""Read HorseGPT and worktree locations from control/paths.env."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATHS_FILE = ROOT / "control" / "paths.env"


def load_paths(path: Path) -> dict[str, str]:
    env = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip()
    return env


def horse_and_worktrees(path: Path | None = None) -> tuple[str, str]:
    env = load_paths(path or PATHS_FILE)
    try:
        return env["HORSEGPT_DIR"], env["WORKTREES_DIR"]
    except KeyError as exc:
        raise KeyError("HORSEGPT_DIR and WORKTREES_DIR must come from paths.env") from exc
