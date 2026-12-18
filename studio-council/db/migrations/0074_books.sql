CREATE TABLE IF NOT EXISTS kpi_values (
  node_id TEXT NOT NULL, as_of TEXT NOT NULL, value TEXT NOT NULL,
  colour TEXT NOT NULL CHECK (colour IN ('green','yellow','red','grey')),
  source_ref TEXT, capability_id TEXT,
  CHECK (value <> 'UNKNOWN' OR (colour = 'grey' AND capability_id IS NOT NULL)),
  PRIMARY KEY (node_id, as_of)
);
CREATE TABLE IF NOT EXISTS transactions (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('cash', 'promised')),
  amount_cents INTEGER NOT NULL
);
