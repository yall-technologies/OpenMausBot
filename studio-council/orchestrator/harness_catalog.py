"""Each agent maps to one harness piece."""

import json
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "control" / "harness_pieces.json"


def piece_for(agent: str, path: Path | None = None) -> str:
    catalog = json.loads((path or CATALOG).read_text())
    if agent not in catalog:
        raise ValueError(f"no harness piece for {agent}")
    return catalog[agent]
