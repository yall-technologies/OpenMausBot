"""Six accessibility proofs must be on the item before it can be Verified."""

import json
from pathlib import Path

from orchestrator.db.visual_store import a11y_for, add_a11y

PROCEDURE = Path(__file__).resolve().parents[1] / "control" / "procedures" / "a11y.json"


def checks() -> list[str]:
    return list(json.loads(PROCEDURE.read_text())["checks"])


def attach(conn, item_id: str, folder: Path) -> list[str]:
    stored = []
    for name in checks():
        shot = folder / f"{name}.png"
        if not shot.is_file() or shot.stat().st_size == 0:
            raise ValueError(f"missing screenshot for {name}")
        add_a11y(conn, item_id, name, str(shot))
        stored.append(name)
    return stored


def ready_to_verify(conn, item_id: str) -> bool:
    found = a11y_for(conn, item_id)
    if len(found) != len(checks()):
        return False
    return all(Path(row["shot_path"]).is_file() and Path(row["shot_path"]).stat().st_size for row in found)
