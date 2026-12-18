#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH="."
python3 -m pytest tests/test_inbox_live.py tests/test_service_live.py --tb=short
