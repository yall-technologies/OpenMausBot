CREATE TABLE IF NOT EXISTS locked_tests (
  milestone TEXT NOT NULL,
  path TEXT NOT NULL,
  sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
  PRIMARY KEY (milestone, path)
);

CREATE TABLE IF NOT EXISTS objection_notes (
  id TEXT PRIMARY KEY,
  milestone TEXT NOT NULL,
  claim TEXT NOT NULL,
  blocks INTEGER NOT NULL DEFAULT 0 CHECK (blocks IN (0, 1)),
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS owner_overrides (
  id TEXT PRIMARY KEY,
  owner_words TEXT NOT NULL,
  council_case TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS council_replies (
  id TEXT PRIMARY KEY,
  role TEXT NOT NULL,
  body_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
