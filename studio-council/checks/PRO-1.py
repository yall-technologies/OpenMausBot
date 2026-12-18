#!/usr/bin/env python3
"""Exit 0 when the planted case holds and 10 when it does not."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orchestrator.council_checks import run
sys.exit(run(Path(__file__).stem, json.loads(sys.stdin.read())))
