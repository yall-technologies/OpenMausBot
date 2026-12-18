CREATE TABLE IF NOT EXISTS escalation_closes (
  escalation_id TEXT PRIMARY KEY,
  playbook_id TEXT NOT NULL CHECK (length(playbook_id) > 0),
  closed_at TEXT NOT NULL
);
