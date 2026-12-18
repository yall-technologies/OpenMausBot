-- Local SQLite (tracker.db). Adds the wheel, votes, and recall tables.
-- Existing items, decision_log, approvals, project_sheet, and guards stay.
-- Postgres has its own file. Do not run this file on Supabase.

CREATE TABLE IF NOT EXISTS schema_migrations (
  id TEXT PRIMARY KEY,
  applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY,
  goal TEXT NOT NULL,
  roles TEXT,
  done_when TEXT,
  fixed_rules TEXT,
  cited_laws TEXT,
  money_caps TEXT,
  release_rules TEXT,
  proof_accounts TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS wheel_seats (
  seat_number INTEGER PRIMARY KEY,
  seat_key TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  council_key TEXT NOT NULL,
  quadrant TEXT NOT NULL,
  is_hub INTEGER NOT NULL DEFAULT 0,
  stop_right INTEGER NOT NULL DEFAULT 0,
  looks_at TEXT,
  fixes_by TEXT,
  counts_what TEXT,
  tools TEXT,
  skills TEXT,
  reads_tables TEXT,
  writes_tables TEXT,
  part3_metric INTEGER
);

CREATE TABLE IF NOT EXISTS ripple_edges (
  id INTEGER PRIMARY KEY,
  from_seat INTEGER NOT NULL REFERENCES wheel_seats(seat_number),
  to_seat INTEGER NOT NULL REFERENCES wheel_seats(seat_number),
  effect TEXT NOT NULL,
  part3_metric INTEGER,
  UNIQUE (from_seat, to_seat)
);

CREATE INDEX IF NOT EXISTS ripple_edges_from ON ripple_edges(from_seat);
CREATE INDEX IF NOT EXISTS ripple_edges_to ON ripple_edges(to_seat);

ALTER TABLE items ADD COLUMN project_id TEXT;
ALTER TABLE items ADD COLUMN parent_ask_id TEXT;
ALTER TABLE items ADD COLUMN quadrant TEXT;
ALTER TABLE items ADD COLUMN ripple_councils TEXT;
ALTER TABLE items ADD COLUMN commit_sha TEXT;
ALTER TABLE items ADD COLUMN proof_vault_path TEXT;
ALTER TABLE items ADD COLUMN verified_by TEXT;

CREATE TRIGGER IF NOT EXISTS enforce_verified_by_inspector
BEFORE UPDATE OF status ON items
WHEN NEW.status = 'Verified'
BEGIN
  SELECT CASE
    WHEN COALESCE(NEW.verified_by, '') NOT IN ('inspector', '@inspector')
    THEN RAISE(ABORT, 'GUARD REFUSED: Only @inspector can set Verified.')
  END;
END;

CREATE TABLE IF NOT EXISTS council_votes (
  vote_id TEXT PRIMARY KEY,
  item_id TEXT,
  council_key TEXT NOT NULL,
  stage TEXT NOT NULL,
  model_used TEXT,
  position TEXT,
  confidence REAL,
  minority_objection TEXT,
  objection_refuted INTEGER NOT NULL DEFAULT 0,
  stop_right_veto INTEGER NOT NULL DEFAULT 0,
  latency_ms INTEGER,
  phoenix_trace_id TEXT,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS council_votes_item ON council_votes(item_id, stage);

ALTER TABLE decision_log ADD COLUMN seats_for TEXT;
ALTER TABLE decision_log ADD COLUMN seats_against TEXT;
ALTER TABLE decision_log ADD COLUMN owner_quote TEXT;
ALTER TABLE decision_log ADD COLUMN irreversible INTEGER;

CREATE TABLE IF NOT EXISTS organizational_memory (
  id TEXT PRIMARY KEY,
  project_id TEXT,
  quadrant TEXT,
  council_key TEXT,
  seat_number INTEGER,
  kind TEXT NOT NULL,
  title TEXT,
  body TEXT NOT NULL,
  source_ref TEXT,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS organizational_memory_shard
  ON organizational_memory(project_id, quadrant, council_key, seat_number);

CREATE VIRTUAL TABLE IF NOT EXISTS organizational_memory_fts USING fts5(
  title, body, content='organizational_memory', content_rowid='rowid',
  tokenize='porter unicode61'
);

CREATE TRIGGER IF NOT EXISTS organizational_memory_ai
AFTER INSERT ON organizational_memory BEGIN
  INSERT INTO organizational_memory_fts(rowid, title, body)
  VALUES (new.rowid, new.title, new.body);
END;

CREATE TRIGGER IF NOT EXISTS organizational_memory_ad
AFTER DELETE ON organizational_memory BEGIN
  INSERT INTO organizational_memory_fts(organizational_memory_fts, rowid, title, body)
  VALUES ('delete', old.rowid, old.title, old.body);
END;

CREATE TRIGGER IF NOT EXISTS organizational_memory_au
AFTER UPDATE ON organizational_memory BEGIN
  INSERT INTO organizational_memory_fts(organizational_memory_fts, rowid, title, body)
  VALUES ('delete', old.rowid, old.title, old.body);
  INSERT INTO organizational_memory_fts(rowid, title, body)
  VALUES (new.rowid, new.title, new.body);
END;

CREATE TABLE IF NOT EXISTS part3_metrics (
  id INTEGER PRIMARY KEY,
  metric_no INTEGER NOT NULL,
  project_id TEXT,
  value TEXT,
  note TEXT,
  recorded_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS part3_metrics_no_time ON part3_metrics(metric_no, recorded_at);

CREATE TABLE IF NOT EXISTS three_way_matches (
  id TEXT PRIMARY KEY,
  project_id TEXT,
  main_commit TEXT,
  live_build TEXT,
  db_migrations TEXT,
  passed INTEGER NOT NULL,
  checked_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS guards_audit (
  id INTEGER PRIMARY KEY,
  guard_id TEXT NOT NULL,
  state TEXT NOT NULL,
  proof TEXT,
  tested_at TEXT NOT NULL
);
