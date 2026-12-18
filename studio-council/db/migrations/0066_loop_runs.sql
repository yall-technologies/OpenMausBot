CREATE TABLE IF NOT EXISTS loop_runs (
  id TEXT PRIMARY KEY, loop_id TEXT NOT NULL, started_at TEXT NOT NULL, seconds REAL NOT NULL,
  result TEXT NOT NULL CHECK (result IN ('fine','tripped','broken')), exit_code INTEGER NOT NULL,
  output_path TEXT NOT NULL, item_id TEXT, tokens INTEGER NOT NULL DEFAULT 0,
  CHECK (result <> 'tripped' OR item_id IS NOT NULL)
);
