CREATE TABLE IF NOT EXISTS merge_overrides (
  id TEXT PRIMARY KEY,
  item_kind TEXT NOT NULL,
  owner_words TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS release_runs (
  id TEXT PRIMARY KEY,
  stage TEXT NOT NULL CHECK (stage IN ('family','small','everyone','rolled_back')),
  bad INTEGER NOT NULL DEFAULT 0,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS readiness_runs (
  id TEXT PRIMARY KEY,
  line TEXT NOT NULL,
  passed INTEGER NOT NULL,
  at TEXT NOT NULL
);
