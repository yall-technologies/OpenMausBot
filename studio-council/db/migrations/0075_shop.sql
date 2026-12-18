CREATE TABLE IF NOT EXISTS money_decisions (
  id TEXT PRIMARY KEY,
  amount INTEGER NOT NULL,
  decided_by TEXT NOT NULL,
  logged_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stage_roles (
  specialist TEXT PRIMARY KEY,
  role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stage_sources (
  specialist TEXT PRIMARY KEY,
  connected INTEGER NOT NULL CHECK (connected IN (0, 1))
);
CREATE TABLE IF NOT EXISTS owner_examples (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  example TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cost_watch (
  id TEXT PRIMARY KEY,
  order_id TEXT NOT NULL,
  renewal TEXT NOT NULL,
  confirmed INTEGER NOT NULL CHECK (confirmed IN (0, 1))
);
CREATE TABLE IF NOT EXISTS intake_messages (
  id TEXT PRIMARY KEY,
  body TEXT NOT NULL,
  sent_at TEXT NOT NULL
);
