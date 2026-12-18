-- Local SQLite. Spend caps, handoff receipts, and turn capture.
-- Do not run this file on Supabase. Do not drop items, votes, or the wheel.

CREATE TABLE IF NOT EXISTS spend_ledger (
  id TEXT PRIMARY KEY,
  virtual_key_id TEXT NOT NULL,
  council_key TEXT NOT NULL,
  model TEXT,
  prompt_tokens INTEGER NOT NULL,
  completion_tokens INTEGER NOT NULL,
  usd REAL NOT NULL,
  day TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS spend_ledger_day ON spend_ledger(virtual_key_id, day);

CREATE TABLE IF NOT EXISTS council_handoffs (
  handoff_id TEXT PRIMARY KEY,
  item_id TEXT,
  from_council TEXT NOT NULL,
  from_key_id TEXT NOT NULL,
  to_council TEXT NOT NULL,
  to_key_id TEXT NOT NULL,
  task_packet TEXT,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  timestamp TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS council_handoffs_item ON council_handoffs(item_id);

CREATE TABLE IF NOT EXISTS turn_capture (
  id TEXT PRIMARY KEY,
  item_id TEXT,
  council_key TEXT NOT NULL,
  virtual_key_id TEXT,
  handoff_id TEXT,
  prompt TEXT,
  response TEXT,
  reasoning TEXT,
  distill_to_super_agent INTEGER NOT NULL DEFAULT 1,
  phoenix_trace_id TEXT,
  created_at TEXT NOT NULL
);

INSERT OR REPLACE INTO schema_migrations (id, applied_at)
VALUES ('20261217193000_governance', datetime('now'));
