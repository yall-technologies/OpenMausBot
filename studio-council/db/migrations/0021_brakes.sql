CREATE TABLE IF NOT EXISTS system_controls (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  paused INTEGER NOT NULL DEFAULT 0 CHECK (paused IN (0, 1))
);
INSERT INTO system_controls (id, paused) VALUES (1, 0) ON CONFLICT(id) DO NOTHING;

CREATE TABLE IF NOT EXISTS escalations (
  id TEXT PRIMARY KEY,
  workspace TEXT NOT NULL,
  milestone TEXT NOT NULL,
  verdict TEXT NOT NULL CHECK (verdict IN ('continue', 'change_course', 'cannot_build')),
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS escalations_scope ON escalations(workspace, milestone);

CREATE TABLE IF NOT EXISTS owner_messages (
  id TEXT PRIMARY KEY,
  workspace TEXT NOT NULL,
  milestone TEXT NOT NULL,
  body TEXT NOT NULL CHECK (length(body) > 0),
  created_at TEXT NOT NULL,
  UNIQUE (workspace, milestone)
);

CREATE TABLE IF NOT EXISTS brake_state (
  milestone TEXT PRIMARY KEY,
  workspace TEXT NOT NULL,
  attempt INTEGER NOT NULL DEFAULT 0 CHECK (attempt BETWEEN 0 AND 4),
  plan TEXT NOT NULL DEFAULT 'A' CHECK (plan IN ('A', 'B')),
  escalated INTEGER NOT NULL DEFAULT 0 CHECK (escalated IN (0, 1)),
  escalations INTEGER NOT NULL DEFAULT 0 CHECK (escalations >= 0),
  interrupted INTEGER NOT NULL DEFAULT 0 CHECK (interrupted IN (0, 1)),
  action TEXT,
  signatures_json TEXT NOT NULL DEFAULT '[]',
  root_causes_json TEXT NOT NULL DEFAULT '[]',
  diffs_json TEXT NOT NULL DEFAULT '[]',
  model_rung INTEGER NOT NULL DEFAULT 0 CHECK (model_rung >= 0),
  heals_left INTEGER NOT NULL DEFAULT 4 CHECK (heals_left >= 0),
  has_plan_b INTEGER NOT NULL DEFAULT 0 CHECK (has_plan_b IN (0, 1)),
  question_to TEXT,
  parked INTEGER NOT NULL DEFAULT 0 CHECK (parked IN (0, 1)),
  owner_told INTEGER NOT NULL DEFAULT 0 CHECK (owner_told IN (0, 1))
);

CREATE TABLE IF NOT EXISTS playbooks (
  signature TEXT PRIMARY KEY,
  detect TEXT NOT NULL,
  fix_steps TEXT NOT NULL,
  root_cause TEXT NOT NULL,
  standard_change TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS procedures (
  kind TEXT NOT NULL,
  version INTEGER NOT NULL CHECK (version >= 1),
  steps_json TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (kind, version)
);
