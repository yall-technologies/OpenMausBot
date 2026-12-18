CREATE TABLE IF NOT EXISTS outbox (
  id TEXT PRIMARY KEY,
  recipient TEXT NOT NULL,
  body TEXT NOT NULL,
  sent_at TEXT NOT NULL,
  UNIQUE (recipient, body)
);
