CREATE TABLE IF NOT EXISTS eval_cases (
  id TEXT PRIMARY KEY,
  born_from TEXT NOT NULL,
  role TEXT NOT NULL,
  file TEXT NOT NULL UNIQUE,
  sha256 TEXT NOT NULL,
  held_out INTEGER NOT NULL DEFAULT 0 CHECK (held_out IN (0, 1)),
  retired_at TEXT,
  retired_by TEXT,
  retired_reason TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eval_runs (
  id TEXT PRIMARY KEY,
  suite TEXT NOT NULL CHECK (suite IN ('fast', 'full', 'held_out', 'bakeoff')),
  git_sha TEXT NOT NULL,
  passed INTEGER NOT NULL,
  total INTEGER NOT NULL,
  output_path TEXT NOT NULL,
  created_at TEXT NOT NULL,
  phoenix_experiment_id TEXT
);
CREATE TABLE IF NOT EXISTS eval_failures (
  case_id TEXT PRIMARY KEY REFERENCES eval_cases(id),
  runs INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS improvements (
  id TEXT PRIMARY KEY,
  root_cause_id TEXT REFERENCES root_causes(id),
  complaint_id TEXT,
  kind TEXT NOT NULL CHECK (kind IN ('prompt', 'recall', 'process', 'playbook', 'tool', 'model_route', 'specialist')),
  target_path TEXT NOT NULL,
  diff_path TEXT NOT NULL,
  case_id TEXT NOT NULL REFERENCES eval_cases(id),
  proposer TEXT NOT NULL,
  reviewer TEXT,
  status TEXT NOT NULL DEFAULT 'proposed' CHECK (status IN ('proposed', 'rejected', 'trial', 'kept', 'reverted')),
  run_before TEXT REFERENCES eval_runs(id),
  run_after TEXT REFERENCES eval_runs(id),
  commit_sha TEXT,
  trial_started_at TEXT,
  decided_at TEXT,
  reason TEXT,
  source TEXT NOT NULL CHECK (source IN ('root_causes', 'complaint', 'night', 'local_audit')),
  adds_step INTEGER NOT NULL DEFAULT 0 CHECK (adds_step IN (0, 1)),
  removal_considered TEXT,
  parking_considered TEXT,
  uses INTEGER NOT NULL DEFAULT 0,
  held_for TEXT,
  score_before TEXT,
  score_after TEXT,
  CHECK (reviewer IS NULL OR reviewer <> proposer)
);
CREATE INDEX IF NOT EXISTS idx_improvements_target ON improvements(target_path, status);
CREATE INDEX IF NOT EXISTS idx_eval_cases_held ON eval_cases(held_out, created_at);
CREATE INDEX IF NOT EXISTS idx_eval_runs_suite ON eval_runs(suite, created_at);
CREATE TRIGGER IF NOT EXISTS eval_cases_no_update
BEFORE UPDATE ON eval_cases
BEGIN
  SELECT RAISE(ABORT, 'eval_cases rows are added, never edited');
END;
CREATE TRIGGER IF NOT EXISTS eval_cases_no_delete
BEFORE DELETE ON eval_cases
BEGIN
  SELECT RAISE(ABORT, 'eval_cases rows are added, never edited');
END;
