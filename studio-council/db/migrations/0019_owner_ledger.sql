CREATE TABLE IF NOT EXISTS owner_ledger (
  id TEXT PRIMARY KEY,
  topic TEXT NOT NULL,
  statement TEXT NOT NULL,
  quote TEXT NOT NULL,
  source_message TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('decision', 'fact', 'preference', 'principle', 'correction', 'ask')),
  said_at TEXT NOT NULL,
  logged_at TEXT NOT NULL,
  valid_to TEXT,
  superseded_by TEXT,
  core INTEGER NOT NULL DEFAULT 0
);
CREATE TRIGGER IF NOT EXISTS owner_ledger_no_delete
BEFORE DELETE ON owner_ledger
BEGIN
  SELECT RAISE(ABORT, 'ledger rows are not deleted');
END;
CREATE TRIGGER IF NOT EXISTS owner_ledger_quote_locked
BEFORE UPDATE OF quote ON owner_ledger
BEGIN
  SELECT RAISE(ABORT, 'quote is locked');
END;
CREATE TABLE IF NOT EXISTS owner_terms (
  heard TEXT PRIMARY KEY,
  means TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'confirmed',
  term TEXT,
  heard_as TEXT,
  meaning TEXT,
  ledger_id TEXT
);
INSERT OR IGNORE INTO owner_terms (heard, means) VALUES ('Olama', 'Ollama');
INSERT OR IGNORE INTO owner_terms (heard, means) VALUES ('Hermosi', 'Hormozi');
