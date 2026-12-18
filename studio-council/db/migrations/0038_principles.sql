CREATE TABLE IF NOT EXISTS kpi_values (
  node_id TEXT NOT NULL,
  as_of TEXT NOT NULL,
  value TEXT NOT NULL,
  colour TEXT NOT NULL CHECK (colour IN ('green', 'yellow', 'red', 'grey')),
  source_ref TEXT,
  capability_id TEXT,
  PRIMARY KEY (node_id, as_of),
  CHECK (value <> 'UNKNOWN' OR (colour = 'grey' AND capability_id IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS autonomy (
  subject_kind TEXT NOT NULL CHECK (subject_kind IN ('specialist', 'procedure', 'loop', 'model_seat')),
  subject_id TEXT NOT NULL,
  work_kind TEXT NOT NULL,
  level INTEGER NOT NULL DEFAULT 1 CHECK (level BETWEEN 1 AND 3),
  clean_streak INTEGER NOT NULL DEFAULT 0,
  uses INTEGER NOT NULL DEFAULT 0,
  failures INTEGER NOT NULL DEFAULT 0,
  changed_at TEXT NOT NULL,
  PRIMARY KEY (subject_kind, subject_id, work_kind)
);

CREATE TABLE IF NOT EXISTS parked_log (
  id TEXT PRIMARY KEY,
  subject TEXT NOT NULL,
  source TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('later', 'archived')),
  rule TEXT NOT NULL,
  parked_at TEXT NOT NULL,
  comes_back_when TEXT NOT NULL,
  brought_back_at TEXT,
  brought_back_event_id TEXT,
  CHECK (brought_back_at IS NULL OR brought_back_event_id IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS error_budgets (
  app TEXT NOT NULL,
  window_start TEXT NOT NULL,
  promise TEXT NOT NULL,
  probes INTEGER NOT NULL,
  bad INTEGER NOT NULL,
  used REAL NOT NULL,
  spent INTEGER NOT NULL CHECK (spent IN (0, 1)),
  override_id TEXT,
  PRIMARY KEY (app, window_start)
);
