CREATE TABLE IF NOT EXISTS inbound_bodies (
  id TEXT PRIMARY KEY,
  source TEXT NOT NULL,
  kind TEXT NOT NULL,
  received_at TEXT NOT NULL,
  payload TEXT NOT NULL,
  pulled_at TEXT
);
