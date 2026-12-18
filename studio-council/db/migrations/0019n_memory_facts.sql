CREATE TABLE IF NOT EXISTS memory_facts (
  memory_id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  source TEXT NOT NULL,
  topic TEXT NOT NULL,
  replaced_by TEXT,
  archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1))
);
CREATE TABLE IF NOT EXISTS memory_archive (
  memory_id TEXT PRIMARY KEY,
  body TEXT NOT NULL,
  archived_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fact_rechecks (
  key TEXT PRIMARY KEY,
  queued_at TEXT NOT NULL
);
