CREATE TABLE IF NOT EXISTS workspaces (
  slug TEXT PRIMARY KEY CHECK (slug GLOB '[a-z0-9]*' AND length(slug) BETWEEN 3 AND 40),
  title TEXT NOT NULL, summary TEXT NOT NULL, embedding BLOB,
  path TEXT NOT NULL UNIQUE, branch TEXT NOT NULL UNIQUE,
  state TEXT NOT NULL DEFAULT 'Not started'
    CHECK (state IN ('Not started','In progress','Built','Shown working','Merged','Live','Ready for owner check',
                     'Done','Blocked','Waiting on owner','Ruled out by owner','Parked by owner')),
  verified_at TEXT,
  deadline TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS milestones (
  id TEXT PRIMARY KEY, workspace TEXT NOT NULL REFERENCES workspaces(slug),
  seq INTEGER NOT NULL, title TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'pending'
    CHECK (state IN ('pending','briefed','ordered','typing','gating','reviewing','done','escalated','failed')),
  attempt INTEGER NOT NULL DEFAULT 0 CHECK (attempt BETWEEN 0 AND 4),
  plan TEXT NOT NULL DEFAULT 'A' CHECK (plan IN ('A','B')),
  UNIQUE (workspace, seq)
);
CREATE TABLE IF NOT EXISTS events (
  id TEXT PRIMARY KEY,
  workspace TEXT REFERENCES workspaces(slug), milestone TEXT REFERENCES milestones(id),
  kind TEXT NOT NULL CHECK (kind IN ('intake','plan','brief','work_order','type','gate','review',
                                     'heal','escalate','audit','pr','verdict','report','status')),
  attempt INTEGER NOT NULL DEFAULT 0, step_seq INTEGER NOT NULL DEFAULT 0,
  target_bot TEXT, payload_path TEXT, payload_sha256 TEXT,
  state TEXT NOT NULL DEFAULT 'queued' CHECK (state IN ('queued','claimed','done','failed')),
  claimed_by TEXT, lease_until TEXT, thread_id TEXT, exit_code INTEGER, result_path TEXT,
  created_at TEXT NOT NULL, finished_at TEXT,
  UNIQUE (workspace, milestone, kind, attempt, step_seq)
);
CREATE TABLE IF NOT EXISTS reviews (
  id TEXT PRIMARY KEY, milestone TEXT NOT NULL REFERENCES milestones(id), attempt INTEGER NOT NULL,
  reviewer TEXT NOT NULL, worker TEXT NOT NULL CHECK (reviewer <> worker),
  verdict TEXT NOT NULL CHECK (verdict IN ('pass','fail','stop','not_applicable')), seat INTEGER, reasons_json TEXT NOT NULL, created_at TEXT NOT NULL,
  CHECK (verdict <> 'not_applicable' OR length(reasons_json) >= 60)
);
CREATE TABLE IF NOT EXISTS checks (
  id TEXT PRIMARY KEY, milestone TEXT NOT NULL REFERENCES milestones(id),
  kind TEXT NOT NULL CHECK (kind IN ('acceptance','objection')), raised_by TEXT NOT NULL,
  claim TEXT NOT NULL, test_file TEXT, command TEXT NOT NULL, sha256 TEXT,
  seen_red_at TEXT, ever_failed_on_build INTEGER NOT NULL DEFAULT 0, last_result TEXT
);
CREATE TABLE IF NOT EXISTS gate_runs (
  id TEXT PRIMARY KEY, milestone TEXT NOT NULL REFERENCES milestones(id), attempt INTEGER NOT NULL,
  command TEXT NOT NULL, exit_code INTEGER NOT NULL, output_path TEXT NOT NULL,
  failure_signature TEXT, diff_sha256 TEXT, commit_sha TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS duplicates (
  copy_path TEXT PRIMARY KEY, should_use TEXT, status TEXT
);
CREATE TABLE IF NOT EXISTS inbox_items (
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, text TEXT NOT NULL, embedding BLOB,
  workspace TEXT REFERENCES workspaces(slug), component TEXT,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','asked','planned','done','dropped')),
  source_message_ids TEXT NOT NULL, proof_kind TEXT, proof_ref TEXT, proof_by TEXT, worker TEXT,
  CHECK (status <> 'done' OR (proof_ref IS NOT NULL AND proof_by IS NOT NULL AND proof_by <> worker))
);
CREATE TABLE IF NOT EXISTS project_sheet (
  workspace TEXT PRIMARY KEY REFERENCES workspaces(slug),
  goal TEXT, users_roles TEXT, done_when TEXT, "using" TEXT, fixed_rules_json TEXT,
  owner_wishes TEXT, money_limits TEXT, release_rule TEXT, proof_accounts_json TEXT, switched_off_json TEXT
);
CREATE VIEW IF NOT EXISTS v_items AS
SELECT inbox_items.id, inbox_items.kind, inbox_items.text, inbox_items.status, inbox_items.workspace,
       workspaces.state AS workspace_state
FROM inbox_items LEFT JOIN workspaces ON workspaces.slug = inbox_items.workspace;
CREATE TABLE IF NOT EXISTS journey_grid (
  workspace TEXT NOT NULL REFERENCES workspaces(slug),
  journey TEXT NOT NULL, role TEXT NOT NULL, principle TEXT NOT NULL, grade TEXT, proof_ref TEXT
);
CREATE TABLE IF NOT EXISTS decision_log (
  id TEXT PRIMARY KEY, question TEXT NOT NULL, options_json TEXT, seats_for TEXT, seats_against TEXT,
  chain TEXT, decision TEXT, reasons_for_no TEXT, owner_seat TEXT, can_undo TEXT, governs TEXT,
  logged_at TEXT NOT NULL, logged_after_work TEXT
);
CREATE TABLE IF NOT EXISTS approvals (
  id TEXT PRIMARY KEY, change TEXT NOT NULL, owner_words_or_link TEXT, at TEXT, backup TEXT, undo_tried TEXT
);
CREATE TABLE IF NOT EXISTS attorney_list (
  question TEXT, cited_rule TEXT, item TEXT, answer TEXT, at TEXT
);
CREATE TABLE IF NOT EXISTS guards (
  name TEXT PRIMARY KEY, where_set TEXT, state TEXT, last_wrong_move_test TEXT, result TEXT
);
CREATE TABLE IF NOT EXISTS organizational_memory (
  id TEXT PRIMARY KEY, kind TEXT, title TEXT, body TEXT, workspace TEXT, role TEXT, task_kind TEXT,
  source_ref TEXT, trust TEXT, embedding BLOB, embedding_model TEXT, embedding_dim INTEGER,
  uses INTEGER, last_used TEXT, created_at TEXT
);
