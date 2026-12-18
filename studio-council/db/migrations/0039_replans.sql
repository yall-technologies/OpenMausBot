CREATE TABLE IF NOT EXISTS mission_finishes (
  mission TEXT NOT NULL,
  task_id TEXT NOT NULL,
  PRIMARY KEY (mission, task_id)
);

CREATE TABLE IF NOT EXISTS mission_replans (
  mission TEXT PRIMARY KEY,
  replans INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS pass_samples (
  id TEXT PRIMARY KEY,
  seat TEXT NOT NULL,
  kind TEXT NOT NULL,
  passed INTEGER NOT NULL CHECK (passed IN (0, 1))
);

CREATE VIEW IF NOT EXISTS v_pass_rate AS
SELECT seat, kind, SUM(passed) * 1.0 / COUNT(*) AS rate
FROM pass_samples
GROUP BY seat, kind;
