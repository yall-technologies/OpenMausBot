CREATE TABLE IF NOT EXISTS quality_counts (
  id TEXT PRIMARY KEY,
  night TEXT NOT NULL UNIQUE,
  counts_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS template_signs (
  seat TEXT PRIMARY KEY CHECK (seat IN ('architect','security')),
  signed_at TEXT NOT NULL
);
