CREATE TABLE IF NOT EXISTS conduct_events (
  id TEXT PRIMARY KEY,
  e_code TEXT NOT NULL,
  bot TEXT NOT NULL,
  job TEXT NOT NULL,
  what_next TEXT NOT NULL
);
CREATE VIEW IF NOT EXISTS v_open_complaints AS
SELECT id, words, times_said, status FROM complaints WHERE status = 'open';
CREATE VIEW IF NOT EXISTS v_cause_counts AS
SELECT tag, COUNT(*) AS n FROM root_causes GROUP BY tag;
CREATE VIEW IF NOT EXISTS v_improvement_status AS
SELECT status, COUNT(*) AS n FROM improvements GROUP BY status;
CREATE VIEW IF NOT EXISTS v_recall_counts AS
SELECT SUM(CASE WHEN outcome = 'hit' THEN 1 ELSE 0 END) AS hits, COUNT(*) AS n FROM recall_log;
