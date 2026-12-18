CREATE TABLE IF NOT EXISTS arm_model_calls (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS arm_eval_runs (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  passed INTEGER NOT NULL,
  score REAL NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS kit_updates (
  id TEXT PRIMARY KEY,
  lesson TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS preview_alerts (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  detail TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outside_accounts (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('family','new')),
  outside_users INTEGER NOT NULL DEFAULT 0,
  collector TEXT NOT NULL CHECK (collector IN ('stopped','running'))
);
CREATE TABLE IF NOT EXISTS arm_rows (
  id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL,
  name TEXT NOT NULL CHECK (name IN ('report','takedown','help')),
  state TEXT NOT NULL CHECK (state IN ('building','live')),
  UNIQUE (account_id, name)
);
CREATE TABLE IF NOT EXISTS screen_scores (
  screen TEXT PRIMARY KEY,
  score INTEGER NOT NULL,
  at TEXT NOT NULL
);
