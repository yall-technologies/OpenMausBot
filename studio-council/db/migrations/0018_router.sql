CREATE TABLE IF NOT EXISTS routes (
  task_kind TEXT NOT NULL,
  size TEXT NOT NULL CHECK (size IN ('S', 'M', 'L', 'any')),
  risk TEXT NOT NULL,
  model TEXT NOT NULL,
  n INTEGER NOT NULL,
  passed_first_time INTEGER NOT NULL CHECK (passed_first_time <= n),
  median_seconds REAL,
  cost_per_task REAL NOT NULL DEFAULT 0,
  source TEXT NOT NULL,
  last_updated TEXT,
  PRIMARY KEY (task_kind, size, risk, model, source)
);
CREATE TABLE IF NOT EXISTS route_log (
  id TEXT PRIMARY KEY,
  event_id TEXT,
  decided_at TEXT NOT NULL,
  label_json TEXT,
  overrides_json TEXT,
  candidates_json TEXT NOT NULL,
  picked TEXT NOT NULL,
  rule TEXT NOT NULL,
  level INTEGER NOT NULL DEFAULT 0,
  outcome TEXT CHECK (outcome IN ('pass_first', 'pass_after_heal', 'fail')),
  seconds REAL,
  cost REAL
);
