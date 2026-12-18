CREATE TABLE IF NOT EXISTS audits (
  id TEXT PRIMARY KEY, workspace TEXT, started_by TEXT NOT NULL, trigger TEXT NOT NULL,
  state TEXT NOT NULL, cause_id TEXT, report_path TEXT, started_at TEXT NOT NULL, ended_at TEXT
);
CREATE TABLE IF NOT EXISTS daily_health (
  day TEXT PRIMARY KEY,
  verdict TEXT NOT NULL CHECK (verdict IN ('GREEN', 'YELLOW', 'RED')),
  body TEXT NOT NULL,
  created_at TEXT NOT NULL
);
