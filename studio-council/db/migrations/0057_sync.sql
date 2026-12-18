CREATE TABLE IF NOT EXISTS sync_outbox (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  table_name TEXT NOT NULL,
  row_id TEXT NOT NULL,
  row_version INTEGER NOT NULL,
  payload_json TEXT NOT NULL,
  sent INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS cloud_rows (
  table_name TEXT NOT NULL,
  row_id TEXT NOT NULL,
  row_version INTEGER NOT NULL,
  payload_json TEXT NOT NULL,
  PRIMARY KEY (table_name, row_id)
);
CREATE TABLE IF NOT EXISTS copied_rows (
  table_name TEXT NOT NULL,
  row_id TEXT NOT NULL,
  row_version INTEGER NOT NULL,
  payload_json TEXT NOT NULL,
  PRIMARY KEY (table_name, row_id)
);
CREATE TABLE IF NOT EXISTS table_digests (
  table_name TEXT PRIMARY KEY,
  local_digest TEXT NOT NULL,
  cloud_digest TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS report_days (
  day TEXT PRIMARY KEY,
  heard INTEGER NOT NULL,
  started INTEGER NOT NULL,
  shipped INTEGER NOT NULL,
  parked INTEGER NOT NULL,
  gear2 INTEGER NOT NULL,
  questions INTEGER NOT NULL,
  open_defaults INTEGER NOT NULL,
  guessed INTEGER NOT NULL,
  marked_wrong INTEGER NOT NULL,
  messages INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS split_messages (
  message_id TEXT PRIMARY KEY,
  sentences INTEGER NOT NULL,
  landed INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS reading_results (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  marked_wrong INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chatter (
  id TEXT PRIMARY KEY,
  has_result INTEGER NOT NULL
);
CREATE VIEW IF NOT EXISTS v_split_coverage AS
SELECT COUNT(*) AS covered FROM split_messages WHERE sentences > 0 AND sentences = landed;
CREATE VIEW IF NOT EXISTS v_reading_right AS
SELECT kind, SUM(CASE WHEN marked_wrong = 0 THEN 1 ELSE 0 END) AS right_count
FROM reading_results GROUP BY kind;
CREATE VIEW IF NOT EXISTS v_line15 AS
SELECT day, heard, started, shipped, parked, gear2, questions, open_defaults, guessed, marked_wrong, messages
FROM report_days;
