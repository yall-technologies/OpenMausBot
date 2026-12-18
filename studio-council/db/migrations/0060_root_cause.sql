CREATE TABLE IF NOT EXISTS step_runs (
  id TEXT PRIMARY KEY, workspace TEXT NOT NULL REFERENCES workspaces(slug), item_id TEXT NOT NULL,
  step INTEGER NOT NULL CHECK (step BETWEEN 1 AND 11),
  status TEXT NOT NULL CHECK (status IN ('done','failed','skipped','out_of_order')),
  proof_ref TEXT, signed_by TEXT, started_at TEXT NOT NULL, ended_at TEXT,
  CHECK (status <> 'done' OR proof_ref IS NOT NULL),
  UNIQUE (item_id, step, started_at)
);
CREATE TABLE IF NOT EXISTS inbox_raw (
  message_id TEXT PRIMARY KEY, text TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS recall_log (
  id TEXT PRIMARY KEY, event_id TEXT NOT NULL REFERENCES events(id), query TEXT NOT NULL,
  returned_ids TEXT NOT NULL, used_ids TEXT NOT NULL DEFAULT '[]',
  outcome TEXT CHECK (outcome IN ('hit','unused','miss','gap')), judged_at TEXT
);
CREATE TABLE IF NOT EXISTS owner_verdicts (
  id TEXT PRIMARY KEY, message_id TEXT NOT NULL REFERENCES inbox_raw(message_id),
  target_kind TEXT NOT NULL CHECK (target_kind IN ('item','reply','report','audit')), target_id TEXT NOT NULL,
  verdict TEXT NOT NULL CHECK (verdict IN ('right','partly','wrong','unclear')),
  source TEXT NOT NULL CHECK (source IN ('one_word','inferred')), words TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS root_causes (
  id TEXT PRIMARY KEY,
  failure_kind TEXT NOT NULL CHECK (failure_kind IN ('gate','review','escalation','owner_wrong','audit','incident','loop')),
  failure_ref TEXT NOT NULL, workspace TEXT, role TEXT,
  tag TEXT NOT NULL CHECK (tag IN ('tool','process','unmeasured','recall','gap','spec','prompt','model','unknown')),
  method TEXT NOT NULL CHECK (method IN ('rule','replay','andy')),
  evidence_json TEXT NOT NULL, created_at TEXT NOT NULL,
  UNIQUE (failure_kind, failure_ref)
);
CREATE TABLE IF NOT EXISTS coverage_gaps (
  id TEXT PRIMARY KEY, workspace TEXT NOT NULL, council TEXT NOT NULL
);
CREATE VIEW IF NOT EXISTS v_coverage_missing AS
SELECT id, workspace, council FROM coverage_gaps;
CREATE TABLE IF NOT EXISTS replays (
  id TEXT PRIMARY KEY, failure_ref TEXT NOT NULL, changed TEXT NOT NULL,
  before_result TEXT NOT NULL, after_result TEXT NOT NULL, worktree TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS replay_queue (
  id TEXT PRIMARY KEY, failure_ref TEXT NOT NULL, change_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS briefs (
  id TEXT PRIMARY KEY, item_id TEXT NOT NULL, returned_ids TEXT NOT NULL,
  intent_missing TEXT NOT NULL DEFAULT '[]', body TEXT NOT NULL, model TEXT NOT NULL, owner_words TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS open_failures (
  failure_kind TEXT NOT NULL, failure_ref TEXT NOT NULL, workspace TEXT, item_id TEXT NOT NULL,
  milestone_id TEXT NOT NULL, role TEXT, worktree TEXT NOT NULL, event_id TEXT NOT NULL,
  text TEXT NOT NULL, created_at TEXT NOT NULL,
  PRIMARY KEY (failure_kind, failure_ref)
);
CREATE TABLE IF NOT EXISTS escalations (
  id TEXT PRIMARY KEY, workspace TEXT, milestone TEXT, reason TEXT NOT NULL,
  kind TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reaudit_triggers (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_replays_failure ON replays(failure_ref);
CREATE INDEX IF NOT EXISTS idx_replay_queue_failure ON replay_queue(failure_ref);
CREATE INDEX IF NOT EXISTS idx_root_causes_created ON root_causes(created_at);
CREATE INDEX IF NOT EXISTS idx_root_causes_tag_created ON root_causes(tag, created_at);
CREATE INDEX IF NOT EXISTS idx_step_runs_item ON step_runs(item_id, status);
CREATE INDEX IF NOT EXISTS idx_open_failures_item ON open_failures(item_id);
CREATE TRIGGER IF NOT EXISTS replays_cap_three
BEFORE INSERT ON replays
BEGIN
  SELECT RAISE(ABORT, 'a fourth replay for one failure is refused')
  WHERE (SELECT COUNT(*) FROM replays WHERE failure_ref = NEW.failure_ref) >= 3;
END;
CREATE TRIGGER IF NOT EXISTS root_causes_evidence_shape
BEFORE INSERT ON root_causes
BEGIN
  SELECT RAISE(ABORT, 'evidence_json must hold replay ids, the one change, and both results')
  WHERE json_valid(NEW.evidence_json) = 0
     OR ifnull(json_type(NEW.evidence_json, '$.replay_ids'), '') != 'array'
     OR ifnull(json_type(NEW.evidence_json, '$.changed'), '') != 'text'
     OR ifnull(json_type(NEW.evidence_json, '$.before'), '') != 'text'
     OR ifnull(json_type(NEW.evidence_json, '$.after'), '') != 'text';
END;
