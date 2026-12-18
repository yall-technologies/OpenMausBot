CREATE TABLE IF NOT EXISTS transcript_turns (
  id TEXT PRIMARY KEY, thread_id TEXT, call_id TEXT, speaker TEXT NOT NULL, to_bot TEXT,
  text TEXT NOT NULL, text_corrected TEXT, spoken INTEGER NOT NULL DEFAULT 0, audio_path TEXT,
  said_at TEXT NOT NULL, source_id TEXT,
  delivered TEXT NOT NULL DEFAULT 'yes' CHECK (delivered IN ('yes','held','dropped','rejected','shadow'))
);
CREATE TRIGGER IF NOT EXISTS turns_no_delete BEFORE DELETE ON transcript_turns
BEGIN
  SELECT RAISE(ABORT, 'transcripts are append-only');
END;
CREATE TABLE IF NOT EXISTS failure_taxonomy (
  cause TEXT PRIMARY KEY, meaning TEXT NOT NULL, added_at TEXT NOT NULL, first_example TEXT
);
CREATE TABLE IF NOT EXISTS mined_moments (
  id TEXT PRIMARY KEY, turn_id TEXT NOT NULL REFERENCES transcript_turns(id), trigger TEXT NOT NULL,
  original_turn_id TEXT REFERENCES transcript_turns(id), quote TEXT,
  cause TEXT REFERENCES failure_taxonomy(cause), family_of TEXT REFERENCES mined_moments(id),
  ledger_id TEXT REFERENCES owner_ledger(id), case_id TEXT, mined_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rules_registry (
  id TEXT PRIMARY KEY, file TEXT NOT NULL, locator TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('stop','cap','owner_ask')), text TEXT NOT NULL,
  source_ledger_id TEXT REFERENCES owner_ledger(id), UNIQUE (file, locator)
);
CREATE TABLE IF NOT EXISTS corrections_log (
  id TEXT PRIMARY KEY, ledger_id TEXT NOT NULL REFERENCES owner_ledger(id),
  hits_found INTEGER NOT NULL, hits_fixed INTEGER NOT NULL CHECK (hits_fixed <= hits_found),
  case_id TEXT, closed_at TEXT
);
CREATE TABLE IF NOT EXISTS playbooks (
  signature TEXT PRIMARY KEY, detect TEXT NOT NULL, fix_steps TEXT NOT NULL,
  root_cause TEXT NOT NULL, standard_change TEXT NOT NULL,
  uses INTEGER NOT NULL DEFAULT 0, last_used TEXT
);
CREATE TABLE IF NOT EXISTS audits (
  id TEXT PRIMARY KEY, workspace TEXT, started_by TEXT NOT NULL, trigger TEXT NOT NULL,
  state TEXT NOT NULL, cause_id TEXT, report_path TEXT, started_at TEXT NOT NULL, ended_at TEXT
);
