CREATE TABLE IF NOT EXISTS step_runs (
  id TEXT PRIMARY KEY,
  workspace TEXT NOT NULL,
  item_id TEXT NOT NULL,
  step INTEGER NOT NULL CHECK (step BETWEEN 1 AND 11),
  status TEXT NOT NULL CHECK (status IN ('done', 'failed', 'skipped', 'out_of_order')),
  proof_ref TEXT,
  signed_by TEXT,
  started_at TEXT NOT NULL,
  ended_at TEXT,
  CHECK (status <> 'done' OR proof_ref IS NOT NULL),
  UNIQUE (item_id, step, started_at)
);
CREATE TABLE IF NOT EXISTS recall_log (
  id TEXT PRIMARY KEY,
  event_id TEXT,
  query TEXT,
  returned_ids TEXT,
  used_ids TEXT NOT NULL DEFAULT '[]',
  outcome TEXT CHECK (outcome IN ('hit', 'unused', 'miss', 'gap')),
  judged_at TEXT
);
CREATE TABLE IF NOT EXISTS owner_verdicts (
  id TEXT PRIMARY KEY,
  message_id TEXT,
  target_kind TEXT,
  target_id TEXT,
  verdict TEXT CHECK (verdict IN ('right', 'partly', 'wrong', 'unclear')),
  source TEXT CHECK (source IN ('one_word', 'inferred')),
  words TEXT,
  created_at TEXT,
  counted INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS root_causes (
  id TEXT PRIMARY KEY,
  failure_kind TEXT,
  failure_ref TEXT,
  workspace TEXT,
  role TEXT,
  tag TEXT,
  method TEXT,
  evidence_json TEXT,
  created_at TEXT,
  UNIQUE (failure_kind, failure_ref)
);
CREATE TABLE IF NOT EXISTS complaints (
  id TEXT PRIMARY KEY,
  first_message_id TEXT,
  words TEXT,
  about TEXT,
  times_said INTEGER NOT NULL DEFAULT 1,
  last_said_at TEXT,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'fix_on_trial', 'fixed', 'recurred')),
  improvement_id TEXT
);
