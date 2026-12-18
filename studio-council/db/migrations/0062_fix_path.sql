CREATE TABLE IF NOT EXISTS procedures (
  id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL,
  size TEXT NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('win', 'failure')),
  body TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS work_items (
  id TEXT PRIMARY KEY,
  size TEXT NOT NULL CHECK (size IN ('S', 'M', 'L')),
  first_passed INTEGER NOT NULL CHECK (first_passed IN (0, 1)),
  body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS complaints (
  id TEXT PRIMARY KEY,
  words TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'fix_on_trial', 'fixed', 'recurred')),
  times_said INTEGER NOT NULL DEFAULT 1,
  improvement_id TEXT
);
CREATE TABLE IF NOT EXISTS role_metrics (
  role TEXT NOT NULL,
  day TEXT NOT NULL,
  first_pass REAL NOT NULL,
  owner_right REAL NOT NULL,
  recall REAL NOT NULL,
  PRIMARY KEY (role, day)
);
CREATE TABLE IF NOT EXISTS shadow_runs (
  id TEXT PRIMARY KEY,
  improvement_id TEXT NOT NULL REFERENCES improvements(id),
  messages INTEGER NOT NULL,
  live_score REAL NOT NULL,
  candidate_score REAL NOT NULL,
  won INTEGER NOT NULL CHECK (won IN (0, 1)),
  delivered INTEGER NOT NULL DEFAULT 0 CHECK (delivered = 0),
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_procedures_item ON procedures(item_id);
CREATE INDEX IF NOT EXISTS idx_role_metrics_day ON role_metrics(role, day);
CREATE INDEX IF NOT EXISTS idx_shadow_improvement ON shadow_runs(improvement_id);
