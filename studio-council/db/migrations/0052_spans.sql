ALTER TABLE workspaces ADD COLUMN mission_fit TEXT;
CREATE TABLE IF NOT EXISTS model_spans (
  id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL,
  workspace TEXT NOT NULL,
  milestone TEXT NOT NULL,
  model TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chaos_results (
  id TEXT PRIMARY KEY,
  release_id TEXT NOT NULL,
  fault TEXT NOT NULL,
  ok INTEGER NOT NULL,
  message TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS widget_answers (
  item_id TEXT PRIMARY KEY,
  answer TEXT NOT NULL CHECK (answer IN ('yes','no'))
);
