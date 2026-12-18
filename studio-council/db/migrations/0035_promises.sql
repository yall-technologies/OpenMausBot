CREATE TABLE IF NOT EXISTS promises (
  id TEXT PRIMARY KEY,
  council TEXT NOT NULL,
  week TEXT NOT NULL,
  promised INTEGER NOT NULL,
  done INTEGER NOT NULL
);

CREATE VIEW IF NOT EXISTS v_promise_kept AS
SELECT council, week, promised, done FROM promises;

CREATE TABLE IF NOT EXISTS promise_misses (
  id TEXT PRIMARY KEY,
  council TEXT NOT NULL,
  week TEXT NOT NULL,
  reason TEXT NOT NULL,
  root_cause TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plan_ratios (
  kind TEXT NOT NULL,
  actual REAL NOT NULL,
  first_forecast REAL NOT NULL
);
