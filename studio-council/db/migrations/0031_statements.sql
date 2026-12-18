CREATE TABLE IF NOT EXISTS statements (
  id TEXT PRIMARY KEY,
  said_at TEXT NOT NULL,
  body TEXT NOT NULL,
  locked INTEGER NOT NULL DEFAULT 0 CHECK (locked IN (0, 1)),
  replaced_by TEXT,
  gear2 TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS guessed_terms (
  term TEXT PRIMARY KEY,
  reading TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS problem_rows (
  id TEXT PRIMARY KEY,
  claim TEXT NOT NULL,
  area TEXT NOT NULL,
  times INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fix_proposals (
  id TEXT PRIMARY KEY,
  problem_id TEXT NOT NULL,
  proposal TEXT NOT NULL,
  created_at TEXT NOT NULL
);
