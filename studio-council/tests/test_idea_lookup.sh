#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
exec python3 -m pytest tests/test_idea_lookup.py -q
