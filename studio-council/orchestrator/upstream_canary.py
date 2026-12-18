"""Run the contract on a spare copy of upstream and leave the live folder alone when it is red."""

import shutil
import subprocess
from pathlib import Path


def run(upstream: Path, live: Path, broken: bool) -> dict:
    spare = upstream.parent / f"{upstream.name}-spare"
    if spare.exists():
        shutil.rmtree(spare)
    subprocess.run(["git", "clone", "--local", str(upstream), str(spare)], check=True, capture_output=True)
    before = _snapshot(live)
    contract = (spare / "contract.txt").read_text() == "widget\n"
    if broken or not contract:
        return {"recorded": "red", "live_unchanged": _snapshot(live) == before}
    return {"recorded": "green", "live_unchanged": _snapshot(live) == before, "spare": str(spare)}


def _snapshot(folder: Path) -> list[tuple[str, bytes]]:
    if not folder.exists():
        return []
    rows = []
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            rows.append((str(path.relative_to(folder)), path.read_bytes()))
    return rows
