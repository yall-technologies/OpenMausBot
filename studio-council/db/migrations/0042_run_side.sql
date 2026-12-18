ALTER TABLE inbox_items ADD COLUMN signature TEXT;
ALTER TABLE inbox_items ADD COLUMN loop_id TEXT;
ALTER TABLE inbox_items ADD COLUMN trip_count INTEGER NOT NULL DEFAULT 1;
CREATE TABLE IF NOT EXISTS loop_runs (
  id TEXT PRIMARY KEY,
  loop_id TEXT NOT NULL,
  started_at TEXT NOT NULL,
  seconds REAL NOT NULL,
  result TEXT NOT NULL CHECK (result IN ('fine','tripped','broken')),
  exit_code INTEGER NOT NULL,
  output_path TEXT NOT NULL,
  item_id TEXT,
  tokens INTEGER NOT NULL DEFAULT 0,
  by_hand INTEGER NOT NULL DEFAULT 0,
  CHECK (result <> 'tripped' OR item_id IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS key_registry (
  id TEXT PRIMARY KEY,
  capability_id TEXT NOT NULL,
  vendor TEXT NOT NULL,
  scope TEXT NOT NULL,
  access TEXT NOT NULL CHECK (access IN ('read','write')),
  used_by TEXT NOT NULL,
  stored_in TEXT NOT NULL,
  expires_at TEXT,
  revoke_steps TEXT NOT NULL,
  last_review_at TEXT NOT NULL,
  proves_as TEXT,
  proved_at TEXT
);
CREATE TABLE IF NOT EXISTS root_causes (
  id TEXT PRIMARY KEY,
  failure_kind TEXT NOT NULL CHECK (failure_kind IN (
    'tool','process','unmeasured','recall','spec','prompt','incident','loop'
  )),
  summary TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS incidents (
  id TEXT PRIMARY KEY,
  app TEXT NOT NULL,
  opened_at TEXT NOT NULL,
  detected_by TEXT NOT NULL,
  minutes_to_detect REAL,
  status_note TEXT,
  closed_at TEXT,
  root_cause_id TEXT,
  new_check_id TEXT,
  CHECK (closed_at IS NULL OR (root_cause_id IS NOT NULL AND new_check_id IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS inbound_events (
  id TEXT PRIMARY KEY,
  source TEXT NOT NULL,
  kind TEXT NOT NULL,
  received_at TEXT NOT NULL,
  payload_path TEXT NOT NULL,
  signature_ok INTEGER NOT NULL CHECK (signature_ok = 1),
  item_id TEXT,
  handled_at TEXT
);
CREATE TABLE IF NOT EXISTS loop_cursors (
  loop_id TEXT PRIMARY KEY,
  last_item_id TEXT NOT NULL,
  moved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS branch_keeps (
  branch TEXT PRIMARY KEY,
  keep_until TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS schedules_due ON schedules(state, when_iso);
CREATE INDEX IF NOT EXISTS loop_runs_loop ON loop_runs(loop_id, started_at);
CREATE INDEX IF NOT EXISTS incidents_app ON incidents(app, opened_at);
