CREATE TABLE IF NOT EXISTS schedules (
  id TEXT PRIMARY KEY,
  workspace TEXT,
  what TEXT NOT NULL,
  when_iso TEXT,
  cron TEXT,
  who TEXT,
  state TEXT NOT NULL CHECK (state IN ('armed','fired','reported')),
  kind TEXT NOT NULL CHECK (kind IN ('reminder','check','deadline')),
  reason TEXT
);
DROP VIEW IF EXISTS v_status;
CREATE VIEW v_status AS
SELECT
  w.slug AS workspace,
  (SELECT m.title FROM milestones m WHERE m.workspace = w.slug ORDER BY m.seq DESC LIMIT 1) AS milestone,
  w.state AS state,
  (SELECT i.proof_ref FROM inbox_items i WHERE i.workspace = w.slug AND i.status = 'done' ORDER BY i.rowid DESC LIMIT 1) AS last_proof,
  (SELECT i.text FROM inbox_items i WHERE i.workspace = w.slug AND i.status = 'pending' ORDER BY i.rowid LIMIT 1) AS next_step,
  COALESCE(w.forecast_date, w.deadline) AS forecast_date,
  (SELECT group_concat(s.what, '; ') FROM schedules s WHERE s.workspace = w.slug) AS schedules
FROM workspaces w;
