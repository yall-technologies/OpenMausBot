CREATE TABLE IF NOT EXISTS reply_claims (
  message_id TEXT PRIMARY KEY,
  bot TEXT NOT NULL,
  claimed_at TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('holding','answered','cancelled')),
  reply_id TEXT
);
