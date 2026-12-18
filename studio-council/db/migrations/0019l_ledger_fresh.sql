CREATE INDEX IF NOT EXISTS ledger_current ON owner_ledger(topic) WHERE valid_to IS NULL;
CREATE TABLE IF NOT EXISTS transcript_cloud (
  id TEXT PRIMARY KEY,
  text TEXT NOT NULL,
  said_at TEXT NOT NULL
);
