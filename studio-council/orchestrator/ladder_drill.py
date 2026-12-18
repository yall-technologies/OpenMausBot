"""Five written levels. Every missing line points at a playbook row."""

import csv
import json

from orchestrator.paths import ROOT


def ladder() -> list[dict]:
    return json.loads((ROOT / "control" / "capability_ladder.json").read_text())


def playbook_ids() -> set[str]:
    with (ROOT / "db" / "seeds" / "playbooks.csv").open() as handle:
        return {row["signature"] for row in csv.DictReader(handle)}


def report() -> dict:
    levels = ladder()
    known = playbook_ids()
    missing = [row for row in levels if row["playbook"] not in known]
    if len(levels) != 5 or missing:
        raise ValueError("every missing line needs a playbook row")
    lines = [f"{row['level']}: can {row['can']} Missing: {row['missing']} Closes: {row['closes']} ({row['playbook']})" for row in levels]
    return {"levels": [row["level"] for row in levels], "text": "\n".join(lines)}
