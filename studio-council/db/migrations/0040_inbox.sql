CREATE TABLE IF NOT EXISTS inbox_raw (
  message_id TEXT PRIMARY KEY,
  thread_id TEXT NOT NULL,
  author TEXT NOT NULL,
  body TEXT NOT NULL CHECK (length(trim(body)) > 0),
  source TEXT NOT NULL CHECK (source IN ('thread','room','proxy')),
  captured_at TEXT NOT NULL,
  panic_target TEXT
);
CREATE TABLE IF NOT EXISTS owner_ledger (
  id TEXT PRIMARY KEY,
  message_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS grounding_log (
  id TEXT PRIMARY KEY,
  message_id TEXT NOT NULL,
  seconds_to_receipt REAL NOT NULL,
  minutes_to_started REAL,
  receipt_text TEXT NOT NULL,
  model_called INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS owner_terms (
  heard TEXT PRIMARY KEY,
  maps_to TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checkoff_grants (
  item_id TEXT PRIMARY KEY,
  proof_ref TEXT NOT NULL,
  proof_by TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS andy_out (
  id TEXT PRIMARY KEY,
  to_whom TEXT NOT NULL CHECK (to_whom IN ('owner','andy','council')),
  body TEXT NOT NULL CHECK (length(trim(body)) > 0),
  kind TEXT NOT NULL,
  created_at TEXT NOT NULL,
  thread_id TEXT
);
CREATE TABLE IF NOT EXISTS escalations (
  id TEXT PRIMARY KEY,
  workspace TEXT,
  reason TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS asks (
  id TEXT PRIMARY KEY,
  thread_id TEXT,
  question TEXT NOT NULL,
  top_slug TEXT,
  piece_text TEXT,
  piece_kind TEXT,
  source_message_id TEXT,
  asked_at TEXT NOT NULL,
  due_at TEXT,
  answer TEXT,
  answered_at TEXT
);
CREATE TABLE IF NOT EXISTS components (
  id TEXT PRIMARY KEY,
  workspace TEXT REFERENCES workspaces(slug),
  summary TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS system_controls (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
INSERT OR IGNORE INTO system_controls (key, value) VALUES ('paused', '0');
INSERT OR IGNORE INTO system_controls (key, value) VALUES ('stage', '1');
ALTER TABLE workspaces ADD COLUMN paused INTEGER NOT NULL DEFAULT 0;
ALTER TABLE workspaces ADD COLUMN forecast_date TEXT;
CREATE INDEX IF NOT EXISTS inbox_items_status ON inbox_items(status);
CREATE INDEX IF NOT EXISTS inbox_items_workspace ON inbox_items(workspace);
CREATE INDEX IF NOT EXISTS inbox_raw_thread ON inbox_raw(thread_id);
CREATE INDEX IF NOT EXISTS asks_due ON asks(due_at);
CREATE TRIGGER IF NOT EXISTS inbox_text_required
BEFORE INSERT ON inbox_items
WHEN length(trim(NEW.text)) = 0
BEGIN
  SELECT RAISE(ABORT, 'empty item');
END;
CREATE TRIGGER IF NOT EXISTS inbox_insert_not_done
BEFORE INSERT ON inbox_items
WHEN NEW.status = 'done'
BEGIN
  SELECT RAISE(ABORT, 'done only via checkoff');
END;
CREATE TRIGGER IF NOT EXISTS inbox_done_only_checkoff
BEFORE UPDATE OF status ON inbox_items
WHEN NEW.status = 'done'
BEGIN
  SELECT RAISE(ABORT, 'done only via checkoff')
  WHERE NOT EXISTS (
    SELECT 1 FROM checkoff_grants
    WHERE item_id = NEW.id
      AND proof_ref = NEW.proof_ref
      AND proof_by = NEW.proof_by
      AND proof_by <> COALESCE(NEW.worker, '')
  );
END;
