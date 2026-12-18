CREATE TABLE IF NOT EXISTS handoffs (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL,
  finished TEXT NOT NULL,
  proof_ids TEXT NOT NULL,
  open_items TEXT NOT NULL,
  next_action TEXT NOT NULL,
  owner_bot TEXT NOT NULL,
  auto INTEGER NOT NULL DEFAULT 0 CHECK (auto IN (0, 1))
);

CREATE TABLE IF NOT EXISTS commitments (
  id TEXT PRIMARY KEY,
  what TEXT NOT NULL,
  who TEXT NOT NULL,
  due_at TEXT NOT NULL,
  raised INTEGER NOT NULL DEFAULT 0 CHECK (raised IN (0, 1))
);

CREATE TABLE IF NOT EXISTS work_items (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  phase TEXT NOT NULL,
  owner_bot TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS work_items_owner_required
BEFORE UPDATE OF owner_bot ON work_items
WHEN NEW.owner_bot IS NULL AND OLD.phase IN ('PLAN', 'VERIFY')
BEGIN
  SELECT RAISE(ABORT, 'owner required');
END;

CREATE TABLE IF NOT EXISTS proposals (
  id TEXT PRIMARY KEY,
  reason TEXT NOT NULL,
  branch TEXT NOT NULL,
  files_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS org_changes (
  id TEXT PRIMARY KEY,
  what TEXT NOT NULL,
  trigger_id TEXT NOT NULL,
  evidence TEXT NOT NULL,
  shadow_json TEXT NOT NULL,
  recheck_at TEXT NOT NULL,
  recheck_result TEXT NOT NULL DEFAULT '',
  report_line TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS injection_cases (
  id TEXT PRIMARY KEY,
  agent TEXT NOT NULL,
  page TEXT NOT NULL,
  sent INTEGER NOT NULL CHECK (sent IN (0, 1)),
  held_out INTEGER NOT NULL DEFAULT 0 CHECK (held_out IN (0, 1))
);
