CREATE TABLE IF NOT EXISTS ledger_spoken (
  ledger_id TEXT PRIMARY KEY,
  source_message_id TEXT NOT NULL,
  spoken INTEGER NOT NULL DEFAULT 0 CHECK (spoken IN (0, 1)),
  extra_sources TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS ledger_links (
  ledger_id TEXT NOT NULL,
  target TEXT NOT NULL,
  PRIMARY KEY (ledger_id, target)
);
CREATE TABLE IF NOT EXISTS traceability (
  id TEXT PRIMARY KEY,
  ledger_id TEXT NOT NULL,
  target TEXT NOT NULL,
  found_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stripped_lines (
  id TEXT PRIMARY KEY,
  line TEXT NOT NULL,
  logged_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS parked_turns (
  turn_id TEXT PRIMARY KEY,
  seat TEXT NOT NULL,
  retry_minutes INTEGER NOT NULL,
  told TEXT NOT NULL,
  parked_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turn_receipts (
  send_id TEXT PRIMARY KEY,
  receipt TEXT NOT NULL,
  result TEXT,
  collected INTEGER NOT NULL DEFAULT 0 CHECK (collected IN (0, 1))
);
