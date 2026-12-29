"""Add the council engine to MausBot's config and write the council-only team file."""

import copy
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from orchestrator.bot_route import COUNCILS
from orchestrator.hands_gate import instances, load_config
from orchestrator.paths import ROOT

ENGINE = "studio-council"
FILE_LINE = re.compile(r"^(\s*(?:- )?file: )(\S+)$")


def council_engine(key: str, port: int) -> dict:
    entry = copy.deepcopy(instances()[ENGINE])
    entry["environment"] = {entry["config"]["apiKeyEnv"]: key}
    entry["config"]["url"] = f"http://127.0.0.1:{port}/v1"
    return entry


def default_config_path() -> Path:
    return Path(load_config()["studio"]["mausbot_config"]).expanduser()


def built_in_fleet(omb_dir: Path) -> dict:
    fleets = (omb_dir / "server" / "instance-fleets.ts").resolve().as_uri()
    script = f"import({json.dumps(fleets)}).then(m => process.stdout.write(JSON.stringify(m.DEFAULT_FLEET)))"
    done = subprocess.run(["node", "--experimental-strip-types", "-e", script], cwd=omb_dir, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError("could not read MausBot's built-in engines; run pnpm install in the MausBot folder")
    return json.loads(done.stdout)


def install_engine(path: Path, key: str, port: int, omb_dir: Path) -> Path | None:
    body = json.loads(path.read_text()) if path.is_file() else {}
    backup = None
    if path.is_file():
        backup = path.with_name(path.name + ".before-studio")
        if not backup.exists():
            shutil.copy2(path, backup)
            backup.chmod(0o600)
    # A non-empty instances block replaces MausBot's built-in engines, so an empty one starts from them.
    fleet = body.get("instances") or built_in_fleet(omb_dir)
    fleet[ENGINE] = council_engine(key, port)
    body["instances"] = fleet
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".studio-tmp")
    handle = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(handle, "w") as out:
        json.dump(body, out, indent=2)
        out.write("\n")
    os.replace(temp, path)
    return backup


def council_team(text: str) -> str:
    control = ROOT / "control"
    kept, section, skip = [], "", False
    for line in text.splitlines():
        if line and not line.startswith(" "):
            section, skip = line.rstrip(":"), False
        if section == "bots" and line.startswith("  - name: "):
            skip = line.removeprefix("  - name: ").strip() not in COUNCILS
        if skip:
            continue
        if section == "rooms" and line.startswith("      - ") and line.strip()[2:] not in COUNCILS:
            continue
        found = FILE_LINE.match(line)
        if found:
            line = found.group(1) + json.dumps(str(control / found.group(2)))
        kept.append(line)
    return "\n".join(kept) + "\n"


def write_team(folder: Path) -> Path:
    path = folder / "council-team.yaml"
    path.write_text(council_team((ROOT / "control" / "studio-team.yaml").read_text()))
    return path
