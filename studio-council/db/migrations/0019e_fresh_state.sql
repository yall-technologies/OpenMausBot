CREATE TABLE IF NOT EXISTS extract_log (
  id TEXT PRIMARY KEY,
  message_id TEXT NOT NULL,
  outcome TEXT NOT NULL CHECK (outcome IN ('row', 'no_statement')),
  logged_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pair_log (
  id TEXT PRIMARY KEY,
  old_id TEXT NOT NULL,
  new_id TEXT,
  label TEXT NOT NULL,
  asked INTEGER NOT NULL DEFAULT 0 CHECK (asked IN (0, 1))
);
CREATE TABLE IF NOT EXISTS ledger_sources (
  ledger_id TEXT NOT NULL,
  message_id TEXT NOT NULL,
  PRIMARY KEY (ledger_id, message_id)
);
CREATE TABLE IF NOT EXISTS state_facts (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  checked_at TEXT NOT NULL,
  checked_by TEXT NOT NULL,
  ttl_seconds INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS doc_versions (
  path TEXT PRIMARY KEY,
  sha256 TEXT NOT NULL,
  seen_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_cursor (
  bot TEXT PRIMARY KEY,
  last_seq INTEGER NOT NULL,
  updated_at TEXT NOT NULL
);
