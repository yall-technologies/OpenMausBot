"""One job: an offline write lands in the journal and a replay does not double it."""

import os
from pathlib import Path

import pytest

from orchestrator import journal
from orchestrator.db.journal_io import count_rows
from tests.plants import connect


def test_offline_write_is_journaled_and_replayed_once(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("STUDIO_OFFLINE", "1")
    conn = connect(tmp_path)
    row = {
        "id": "j1", "stream": "owner", "stream_seq": 1, "kind": "note",
        "payload": "{}", "occurred_at": "2026-12-18 01:00:00",
    }
    journal.record(conn, row)
    assert count_rows(conn) == 1
    with pytest.raises(Exception):
        journal.record(conn, row)
    assert journal.replay(conn, "2026-12-18 02:00:00") == ["j1"]
    assert journal.replay(conn, "2026-12-18 03:00:00") == []
    assert count_rows(conn) == 1


def test_an_online_write_is_not_journaled(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("STUDIO_OFFLINE", raising=False)
    os.environ.pop("STUDIO_OFFLINE", None)
    conn = connect(tmp_path)
    with pytest.raises(RuntimeError):
        journal.record(conn, {
            "id": "j2", "stream": "owner", "stream_seq": 1, "kind": "note",
            "payload": "{}", "occurred_at": "2026-12-18 01:00:00",
        })
    assert count_rows(conn) == 0
