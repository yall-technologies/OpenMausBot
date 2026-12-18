CREATE TABLE IF NOT EXISTS trace_spans (
  id TEXT PRIMARY KEY,
  correlation_id TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('web', 'queue', 'model')),
  ref TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS memory_reviews (
  id TEXT PRIMARY KEY,
  body TEXT NOT NULL,
  owner TEXT NOT NULL,
  review_by TEXT NOT NULL,
  rechecked_at TEXT
);
