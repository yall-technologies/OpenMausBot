CREATE TABLE IF NOT EXISTS omb_sends (
  send_id TEXT PRIMARY KEY,
  thread_id TEXT NOT NULL,
  exit_code INTEGER NOT NULL,
  stderr TEXT NOT NULL DEFAULT '',
  finished_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dead_letters (
  event_id TEXT PRIMARY KEY,
  reason TEXT NOT NULL,
  exit_code INTEGER,
  recorded_at TEXT NOT NULL
);
