import json
import sys
from pathlib import Path

brief = json.loads(Path("brief.json").read_text())
rule = Path("rule.txt").read_text().strip()
if rule == "memory":
    ok = bool(brief.get("added_memory"))
elif rule == "owner_words":
    ok = brief.get("compiled_from") == "owner_words" and brief.get("hands_model") == brief.get("original_model")
elif rule == "other_model":
    ok = brief.get("hands_model") not in ("", brief.get("original_model"))
else:
    ok = False
sys.exit(0 if ok else 1)
