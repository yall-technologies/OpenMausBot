CREATE TABLE IF NOT EXISTS outbox (
  id TEXT PRIMARY KEY,
  recipient TEXT NOT NULL,
  body TEXT NOT NULL,
  sent_at TEXT NOT NULL,
  UNIQUE (recipient, body)
);
CREATE TABLE IF NOT EXISTS payment_ledger (
  id TEXT PRIMARY KEY,
  account TEXT NOT NULL,
  idempotency_key TEXT NOT NULL UNIQUE,
  state TEXT NOT NULL CHECK (state IN ('failed', 'recovered')),
  amount INTEGER NOT NULL CHECK (amount > 0)
);
