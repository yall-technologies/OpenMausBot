ALTER TABLE release_runs ADD COLUMN probe_exit INTEGER;
ALTER TABLE release_runs ADD COLUMN commit_sha TEXT;
ALTER TABLE release_runs ADD COLUMN metrics TEXT;
CREATE TABLE IF NOT EXISTS probe_samples (
  id TEXT PRIMARY KEY,
  exit_code INTEGER NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lane_locks (
  slug TEXT PRIMARY KEY,
  lane INTEGER NOT NULL CHECK (lane BETWEEN 1 AND 3),
  locked_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inspector_verdicts (
  id TEXT PRIMARY KEY,
  item TEXT,
  verdict TEXT NOT NULL CHECK (verdict IN ('pass','fail')),
  proof_sha TEXT,
  signed_by TEXT NOT NULL,
  signed_at TEXT NOT NULL,
  reasons TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS design_findings (
  id TEXT PRIMARY KEY,
  path TEXT NOT NULL,
  problem TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS engineering_briefs (
  id TEXT PRIMARY KEY,
  goal TEXT NOT NULL,
  reuse_json TEXT NOT NULL,
  missing_json TEXT NOT NULL,
  at TEXT NOT NULL
);
