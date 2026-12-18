#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
python3 -m pytest tests/test_voice.py tests/test_daily.py::DailyTest::test_each_re_audit_trigger_starts_an_audit -q --tb=line
