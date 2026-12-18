CREATE TABLE IF NOT EXISTS trade_facts (
  id INTEGER PRIMARY KEY,
  trade TEXT NOT NULL,
  claim TEXT NOT NULL,
  source TEXT NOT NULL,
  date_read TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trade_cases (
  id INTEGER PRIMARY KEY,
  trade TEXT NOT NULL,
  situation TEXT NOT NULL,
  right_answer TEXT NOT NULL,
  why TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trade_cards (
  trade TEXT PRIMARY KEY,
  asked_at TEXT NOT NULL
);
