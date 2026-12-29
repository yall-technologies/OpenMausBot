CREATE TABLE IF NOT EXISTS council_turns (
  id TEXT PRIMARY KEY,
  council TEXT NOT NULL,
  thread_id TEXT,
  pack_id TEXT,
  state TEXT NOT NULL CHECK (state IN ('running', 'done', 'failed')),
  stage INTEGER NOT NULL DEFAULT 0,
  calls INTEGER NOT NULL DEFAULT 0,
  prompt_tokens INTEGER NOT NULL DEFAULT 0,
  completion_tokens INTEGER NOT NULL DEFAULT 0,
  gate TEXT,
  error TEXT,
  started_at TEXT NOT NULL,
  finished_at TEXT
);
CREATE INDEX IF NOT EXISTS council_turns_started ON council_turns(started_at);
CREATE INDEX IF NOT EXISTS events_state_created ON events(state, created_at);
