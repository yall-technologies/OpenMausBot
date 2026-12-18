CREATE TABLE IF NOT EXISTS plan_nodes (
  id TEXT PRIMARY KEY,
  parent_id TEXT,
  level TEXT NOT NULL CHECK (level IN ('mission', 'goal', 'milestone', 'task')),
  workspace TEXT,
  title TEXT NOT NULL,
  kind TEXT,
  council TEXT,
  owner_seat TEXT,
  state TEXT NOT NULL DEFAULT 'pending',
  p50_min REAL,
  p90_min REAL CHECK (p90_min IS NULL OR p50_min IS NULL OR p90_min >= p50_min),
  done_check TEXT
);
CREATE INDEX IF NOT EXISTS plan_nodes_workspace ON plan_nodes(workspace, level);
CREATE TABLE IF NOT EXISTS plan_edges (
  from_id TEXT NOT NULL,
  to_id TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('needs', 'ripple', 'alt')),
  lag_min REAL NOT NULL DEFAULT 0,
  PRIMARY KEY (from_id, to_id, kind),
  CHECK (kind <> 'needs' OR from_id <> to_id)
);
CREATE INDEX IF NOT EXISTS plan_edges_to ON plan_edges(to_id);
CREATE TABLE IF NOT EXISTS plan_baselines (
  node_id TEXT NOT NULL,
  made_at TEXT NOT NULL,
  baseline_finish TEXT NOT NULL,
  reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS plan_signals (
  id TEXT PRIMARY KEY,
  watch TEXT NOT NULL,
  threshold TEXT NOT NULL,
  opens_kind TEXT NOT NULL,
  owner_seat TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS capacity (
  seat TEXT PRIMARY KEY,
  lanes INTEGER NOT NULL
);
CREATE VIEW IF NOT EXISTS plan_tasks AS
SELECT id, parent_id, workspace, title, kind, council, p50_min, p90_min, done_check
FROM plan_nodes WHERE level = 'task';
