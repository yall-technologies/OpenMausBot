CREATE VIRTUAL TABLE IF NOT EXISTS idea_index USING fts5(
  shelf, ref, title, body, tags, first_said_at UNINDEXED, state UNINDEXED, replug UNINDEXED
);
CREATE TABLE IF NOT EXISTS idea_meta (
  ref TEXT PRIMARY KEY,
  shelf TEXT NOT NULL,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  tags TEXT NOT NULL,
  first_said_at TEXT,
  state TEXT NOT NULL,
  replug TEXT NOT NULL,
  source_file TEXT NOT NULL,
  why TEXT NOT NULL,
  file TEXT NOT NULL,
  step TEXT NOT NULL,
  link TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS idea_lookups (
  id TEXT PRIMARY KEY,
  asked_at TEXT NOT NULL,
  message_id TEXT,
  query TEXT NOT NULL,
  hits_json TEXT NOT NULL,
  answer_kind TEXT NOT NULL CHECK (answer_kind IN ('archive', 'plan', 'built', 'new')),
  plugged_back INTEGER NOT NULL DEFAULT 0,
  was_miss INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS parked_log (
  id TEXT PRIMARY KEY,
  idea_id TEXT NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('parked', 'returned')),
  at TEXT NOT NULL,
  detail TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS idea_work (
  id TEXT PRIMARY KEY,
  idea_id TEXT NOT NULL,
  phase TEXT NOT NULL,
  title TEXT NOT NULL,
  state TEXT NOT NULL
);
