CREATE TABLE IF NOT EXISTS plan_scenarios (
  id TEXT PRIMARY KEY,
  node_id TEXT NOT NULL,
  event TEXT NOT NULL,
  signal_id TEXT NOT NULL,
  likelihood REAL NOT NULL,
  cost_min REAL NOT NULL,
  branch_root TEXT NOT NULL,
  source TEXT NOT NULL,
  rehearsed_at TEXT,
  fired_at TEXT
);

CREATE TABLE IF NOT EXISTS branch_switches (
  id TEXT PRIMARY KEY,
  signal_id TEXT NOT NULL,
  woken TEXT NOT NULL,
  parked TEXT NOT NULL,
  created_at TEXT NOT NULL
);
