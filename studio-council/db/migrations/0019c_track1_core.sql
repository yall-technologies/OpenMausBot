CREATE TABLE IF NOT EXISTS turn_stages (
  turn_id TEXT NOT NULL,
  stage INTEGER NOT NULL CHECK (stage BETWEEN 0 AND 4),
  seat TEXT NOT NULL,
  model TEXT NOT NULL,
  substitute_for TEXT,
  output TEXT,
  state TEXT NOT NULL CHECK (state IN ('running', 'valid', 'failed')),
  tries INTEGER NOT NULL DEFAULT 1,
  PRIMARY KEY (turn_id, stage, seat)
);
CREATE TABLE IF NOT EXISTS outbound_log (
  id TEXT PRIMARY KEY,
  payload_hash TEXT NOT NULL,
  size INTEGER NOT NULL,
  model TEXT NOT NULL,
  result TEXT NOT NULL
);
