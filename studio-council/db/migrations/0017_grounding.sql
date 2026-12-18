CREATE TABLE IF NOT EXISTS context_packs (
  id TEXT PRIMARY KEY,
  message_id TEXT NOT NULL,
  bot TEXT NOT NULL,
  built_at TEXT NOT NULL,
  entry_ids TEXT NOT NULL,
  tokens INTEGER NOT NULL CHECK (tokens <= 2400),
  path TEXT,
  UNIQUE (message_id, bot)
);
CREATE TABLE IF NOT EXISTS grounding_log (
  id TEXT PRIMARY KEY,
  pack_id TEXT NOT NULL REFERENCES context_packs(id),
  replied_at TEXT NOT NULL,
  result TEXT,
  failed_check TEXT,
  asked_question INTEGER NOT NULL DEFAULT 0
);
CREATE TRIGGER IF NOT EXISTS grounding_after_pack
BEFORE INSERT ON grounding_log
WHEN NEW.replied_at < (SELECT built_at FROM context_packs WHERE id = NEW.pack_id)
BEGIN
  SELECT RAISE(ABORT, 'reply before pack');
END;
CREATE TABLE IF NOT EXISTS questions_asked (
  id TEXT PRIMARY KEY,
  text TEXT,
  embedding BLOB,
  asked_at TEXT,
  answer_message_id TEXT,
  answer TEXT
);
