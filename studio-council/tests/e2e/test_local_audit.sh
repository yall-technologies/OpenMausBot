#!/bin/sh
# Fixture: "local audit studiohello" pauses only that workspace, writes the report, and resumes.
set -eu
cd "$(dirname "$0")/../.."
python3 -m pytest tests/test_local_audit.py -q --tb=line
