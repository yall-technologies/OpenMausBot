CREATE TABLE IF NOT EXISTS measures (
  name TEXT NOT NULL,
  inputs_hash TEXT NOT NULL,
  result TEXT NOT NULL,
  PRIMARY KEY (name, inputs_hash)
);
CREATE TABLE IF NOT EXISTS ship_releases (
  id TEXT PRIMARY KEY,
  pull_request TEXT NOT NULL,
  merge_commit TEXT NOT NULL,
  live_build TEXT NOT NULL,
  database_changes TEXT NOT NULL,
  backup TEXT NOT NULL,
  three_way TEXT NOT NULL,
  matched_at TEXT NOT NULL,
  status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rehearsal_times (
  kind TEXT PRIMARY KEY,
  seconds REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS invites (
  id TEXT PRIMARY KEY,
  app TEXT NOT NULL,
  account TEXT NOT NULL,
  family INTEGER NOT NULL,
  seq INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS week_sessions (
  id TEXT PRIMARY KEY,
  app TEXT NOT NULL,
  journeys TEXT NOT NULL,
  stuck TEXT,
  words TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS request_lines (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL,
  journey TEXT NOT NULL,
  text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS customer_replies (
  id TEXT PRIMARY KEY,
  question TEXT NOT NULL,
  source_row TEXT,
  reply TEXT NOT NULL,
  model TEXT NOT NULL,
  graded_by TEXT,
  wrong INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS owner_asks (
  id TEXT PRIMARY KEY,
  n INTEGER NOT NULL,
  kind TEXT NOT NULL,
  deadline TEXT,
  recommendation TEXT,
  asked_at TEXT,
  status TEXT NOT NULL,
  reason TEXT,
  owner_only INTEGER NOT NULL DEFAULT 0,
  ask_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS part2_defaults (
  choice TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
