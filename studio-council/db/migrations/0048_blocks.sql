CREATE TABLE IF NOT EXISTS blocks (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  state TEXT NOT NULL CHECK (state IN ('ready','not_yet')),
  pattern_path TEXT,
  proof_test TEXT,
  owner_council TEXT NOT NULL,
  pattern_item TEXT
);
CREATE TABLE IF NOT EXISTS setup_cards (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  steps TEXT NOT NULL,
  asked_at TEXT
);
CREATE TABLE IF NOT EXISTS outbox (
  id TEXT PRIMARY KEY,
  recipient TEXT NOT NULL,
  body TEXT NOT NULL,
  sent_at TEXT NOT NULL,
  UNIQUE (recipient, body)
);
CREATE TABLE IF NOT EXISTS opt_outs (
  recipient TEXT PRIMARY KEY,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS service_events (
  id TEXT PRIMARY KEY,
  signature_ok INTEGER NOT NULL CHECK (signature_ok = 1),
  fingerprint TEXT NOT NULL UNIQUE,
  applied INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS stored_files (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  name TEXT NOT NULL,
  kind TEXT NOT NULL,
  bytes INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS billing_events (
  id TEXT PRIMARY KEY,
  account TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('trial','upgrade','downgrade','failed_payment','cancel','refund')),
  via TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS payouts (
  id TEXT PRIMARY KEY,
  account TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('sandbox','dispute')),
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS named_test_runs (
  name TEXT PRIMARY KEY,
  exit_code INTEGER NOT NULL,
  seen_red_at TEXT
);
CREATE TABLE IF NOT EXISTS learned_promotions (
  id TEXT PRIMARY KEY,
  slug TEXT NOT NULL,
  data_class TEXT NOT NULL CHECK (data_class = 'learned'),
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS job_runs (
  id TEXT PRIMARY KEY,
  job TEXT NOT NULL,
  idempotency_key TEXT NOT NULL UNIQUE,
  actor TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS live_messages (
  id TEXT PRIMARY KEY,
  room TEXT NOT NULL,
  body TEXT NOT NULL,
  at TEXT NOT NULL
);
