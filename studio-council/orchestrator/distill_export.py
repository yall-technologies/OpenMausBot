"""Write prompt and completion pairs as one jsonl file."""

import json
from pathlib import Path


def write_pairs(pairs: list[dict], path: Path) -> int:
    lines = [json.dumps({"prompt": row["prompt"], "completion": row["completion"]}) for row in pairs]
    path.write_text("\n".join(lines) + ("\n" if lines else ""))
    return len(lines)
