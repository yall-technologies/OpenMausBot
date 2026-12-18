CREATE TABLE IF NOT EXISTS briefs (
  id TEXT PRIMARY KEY,
  workspace TEXT,
  milestone TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN (
    'product','design','architect','engineering','qa-release','ai-council','growth','money',
    'legal-safety','ops-support','office','inspector','ceo','eng-exec','qa-exec','ops-exec','hands'
  )),
  body TEXT NOT NULL CHECK (length(body) > 0),
  hash TEXT NOT NULL CHECK (length(hash) = 64 AND hash GLOB '[0-9a-f]*'),
  memory_ids TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL CHECK (length(created_at) >= 10)
);
CREATE INDEX IF NOT EXISTS briefs_milestone ON briefs(milestone, role);

CREATE TRIGGER IF NOT EXISTS briefs_hash_frozen
BEFORE UPDATE OF hash ON briefs
BEGIN
  SELECT RAISE(ABORT, 'brief hash is immutable');
END;

CREATE TABLE IF NOT EXISTS call_rows (
  id TEXT PRIMARY KEY,
  prompt_id TEXT NOT NULL,
  prompt_hash TEXT NOT NULL CHECK (length(prompt_hash) = 64),
  template_hash TEXT NOT NULL CHECK (length(template_hash) = 64),
  model TEXT NOT NULL CHECK (length(model) > 0),
  seat TEXT NOT NULL CHECK (length(seat) > 0),
  point_of_view TEXT NOT NULL CHECK (length(point_of_view) > 0),
  started_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS call_rows_seat ON call_rows(seat, started_at);

CREATE TABLE IF NOT EXISTS shadow_candidates (
  id TEXT PRIMARY KEY,
  template_hash TEXT NOT NULL,
  schema_valid_rate REAL NOT NULL CHECK (schema_valid_rate BETWEEN 0 AND 1),
  true_objection_rate REAL NOT NULL CHECK (true_objection_rate BETWEEN 0 AND 1),
  would_merge REAL NOT NULL CHECK (would_merge BETWEEN 0 AND 1),
  reached_trial INTEGER NOT NULL DEFAULT 0 CHECK (reached_trial IN (0, 1))
);
