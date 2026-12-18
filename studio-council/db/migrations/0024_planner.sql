CREATE TABLE IF NOT EXISTS task_estimates (
  kind TEXT PRIMARY KEY,
  p50_min REAL NOT NULL,
  p90_min REAL NOT NULL,
  samples INTEGER NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('seed', 'actuals'))
);
CREATE TABLE IF NOT EXISTS task_actuals (
  task_id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  minutes REAL NOT NULL,
  attempts INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS forecasts (
  id TEXT PRIMARY KEY,
  workspace TEXT NOT NULL,
  made_at TEXT NOT NULL,
  p50_finish REAL NOT NULL,
  p80_finish REAL NOT NULL,
  p90_finish REAL NOT NULL,
  critical_path TEXT NOT NULL,
  deadline REAL,
  on_time_probability REAL,
  options_json TEXT
);
