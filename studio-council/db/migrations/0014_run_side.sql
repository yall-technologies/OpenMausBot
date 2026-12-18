CREATE TABLE IF NOT EXISTS system_controls (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
INSERT OR IGNORE INTO system_controls (key, value) VALUES ('paused', '0');
INSERT OR IGNORE INTO system_controls (key, value) VALUES ('stage', '1');
CREATE TABLE IF NOT EXISTS loops (
  id TEXT PRIMARY KEY,
  item_id TEXT,
  state TEXT NOT NULL CHECK (state IN ('fine', 'tripped', 'broken')),
  CHECK (state <> 'tripped' OR item_id IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS incidents (
  id TEXT PRIMARY KEY,
  cause TEXT,
  check_ref TEXT,
  closed_at TEXT,
  CHECK (closed_at IS NULL OR (cause IS NOT NULL AND check_ref IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS inbound_events (
  id TEXT PRIMARY KEY
);
