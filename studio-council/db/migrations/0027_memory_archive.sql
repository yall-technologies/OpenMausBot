CREATE TABLE IF NOT EXISTS memory_versions (
  id TEXT PRIMARY KEY,
  memory_id TEXT NOT NULL,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  kind TEXT NOT NULL,
  trust TEXT NOT NULL,
  superseded_by TEXT NOT NULL,
  reason TEXT NOT NULL
);

CREATE VIEW IF NOT EXISTS memory_archive AS
SELECT memory_id AS id, title, body, kind, trust, superseded_by, reason
FROM memory_versions;
