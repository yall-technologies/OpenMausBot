#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
python3 -m pytest tests/test_one_answer.py -q --tb=line
