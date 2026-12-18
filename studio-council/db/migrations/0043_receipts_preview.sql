ALTER TABLE grounding_log ADD COLUMN seconds_to_receipt REAL;
ALTER TABLE grounding_log ADD COLUMN minutes_to_started REAL;
ALTER TABLE grounding_log ADD COLUMN receipt_text TEXT;
ALTER TABLE grounding_log ADD COLUMN model_called INTEGER NOT NULL DEFAULT 0;
ALTER TABLE grounding_log ADD COLUMN message_id TEXT;
CREATE TABLE IF NOT EXISTS work_orders (
  id TEXT PRIMARY KEY,
  body_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS previews (
  id TEXT PRIMARY KEY,
  mock_approved INTEGER NOT NULL DEFAULT 0,
  released INTEGER NOT NULL DEFAULT 0,
  round INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS preview_journeys (
  preview_id TEXT NOT NULL REFERENCES previews(id),
  journey TEXT NOT NULL,
  round INTEGER NOT NULL,
  answer TEXT,
  note TEXT,
  PRIMARY KEY (preview_id, journey, round)
);
