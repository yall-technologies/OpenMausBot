CREATE TABLE IF NOT EXISTS journal (
  id TEXT PRIMARY KEY,
  stream TEXT NOT NULL,
  stream_seq INTEGER NOT NULL,
  kind TEXT NOT NULL,
  payload TEXT NOT NULL,
  occurred_at TEXT NOT NULL,
  sent_at TEXT,
  UNIQUE (stream, stream_seq)
);
