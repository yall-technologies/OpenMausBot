CREATE TABLE IF NOT EXISTS routine_runs (
  id TEXT PRIMARY KEY,
  routine_id TEXT NOT NULL,
  started_at TEXT NOT NULL,
  result TEXT NOT NULL CHECK (result IN ('fine','broken')),
  prompt_sha TEXT NOT NULL
);
CREATE VIEW IF NOT EXISTS loop_cost AS
SELECT loop_id,
       COUNT(*) AS runs,
       SUM(seconds) AS seconds,
       SUM(tokens) AS tokens
FROM loop_runs
GROUP BY loop_id;
CREATE TRIGGER IF NOT EXISTS inbound_signature_insert
BEFORE INSERT ON inbound_events
WHEN NEW.signature_ok IS NOT NULL AND NEW.signature_ok != 1
BEGIN
  SELECT RAISE(ABORT, 'signature_ok must be 1');
END;
