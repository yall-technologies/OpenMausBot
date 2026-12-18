CREATE TABLE IF NOT EXISTS dispatches (
  id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL,
  bot TEXT NOT NULL,
  seq INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS root_causes (
  id TEXT PRIMARY KEY,
  question TEXT NOT NULL,
  framed TEXT NOT NULL,
  opposite TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS failed_ideas (
  id TEXT PRIMARY KEY,
  idea TEXT NOT NULL UNIQUE,
  reason TEXT NOT NULL,
  created_at TEXT NOT NULL
);
