CREATE TABLE IF NOT EXISTS intents (
  id TEXT PRIMARY KEY,
  inbox_id TEXT NOT NULL,
  body_json TEXT NOT NULL CHECK (length(body_json) > 2),
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS intents_inbox ON intents(inbox_id);

CREATE TABLE IF NOT EXISTS research_runs (
  id TEXT PRIMARY KEY,
  topic TEXT NOT NULL,
  limit_minutes INTEGER NOT NULL CHECK (limit_minutes = 20),
  path TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS research_quarantine (
  id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES research_runs(id),
  url TEXT NOT NULL,
  reason TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS research_quarantine_run ON research_quarantine(run_id);
