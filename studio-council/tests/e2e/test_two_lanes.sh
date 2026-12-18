#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH="."
python3 -m pytest tests/test_two_lanes.py --tb=short
