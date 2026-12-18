CREATE TABLE IF NOT EXISTS mission_audits (
  id TEXT PRIMARY KEY,
  scope TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS owner_notes (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('intake','deploy','cannot_build','shipped','morning')),
  body TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS daily_reports (
  day TEXT PRIMARY KEY,
  lines TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trials (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS council_positions (
  id TEXT PRIMARY KEY,
  decision_id TEXT NOT NULL,
  model TEXT NOT NULL,
  position TEXT NOT NULL,
  signed INTEGER NOT NULL CHECK (signed IN (0, 1))
);
CREATE TABLE IF NOT EXISTS brake_state (
  id TEXT PRIMARY KEY,
  attempt INTEGER NOT NULL,
  plan TEXT NOT NULL CHECK (plan IN ('A','B')),
  escalations INTEGER NOT NULL,
  minutes_left INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS machine_status (
  model TEXT PRIMARY KEY,
  up INTEGER NOT NULL CHECK (up IN (0, 1)),
  memory_mb INTEGER NOT NULL,
  queue INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS route_picks (
  id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL,
  pick TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS item_steps (
  item_id TEXT NOT NULL,
  step INTEGER NOT NULL CHECK (step BETWEEN 1 AND 11),
  state TEXT NOT NULL CHECK (state IN ('done','running','failed','waiting')),
  PRIMARY KEY (item_id, step)
);
CREATE TABLE IF NOT EXISTS proof_shots (
  id TEXT PRIMARY KEY,
  size TEXT NOT NULL,
  finding TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mission_push (
  item_id TEXT PRIMARY KEY,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS status_asks (
  id TEXT PRIMARY KEY,
  panel TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS harness_plugins (
  id TEXT PRIMARY KEY,
  agent TEXT NOT NULL,
  planted TEXT NOT NULL,
  seen_red INTEGER NOT NULL,
  passed INTEGER NOT NULL,
  active INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS studio_catalog (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  added_by_studio INTEGER NOT NULL CHECK (added_by_studio IN (0, 1)),
  owner_seat TEXT NOT NULL,
  test_name TEXT NOT NULL,
  last_verified TEXT,
  undo TEXT NOT NULL
);
