CREATE TABLE IF NOT EXISTS complaints (
  id TEXT PRIMARY KEY, first_message_id TEXT NOT NULL, words TEXT NOT NULL, embedding BLOB,
  about TEXT, times_said INTEGER NOT NULL DEFAULT 1, last_said_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','fix_on_trial','fixed','recurred')),
  improvement_id TEXT
);
CREATE TABLE IF NOT EXISTS shadow_runs (
  id TEXT PRIMARY KEY, improvement_id TEXT NOT NULL, message_id TEXT NOT NULL,
  live_result TEXT NOT NULL, shadow_result TEXT NOT NULL, shadow_turn_id TEXT,
  ran_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS procedures (
  kind TEXT NOT NULL, version INTEGER NOT NULL, steps_json TEXT NOT NULL, updated_at TEXT NOT NULL,
  stress_tested INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (kind, version)
);
CREATE INDEX IF NOT EXISTS idx_shadow_improvement ON shadow_runs(improvement_id);
CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status, last_said_at);
