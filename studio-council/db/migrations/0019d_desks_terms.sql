CREATE TABLE IF NOT EXISTS plan_nodes (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS desk_ledger (
  council TEXT NOT NULL,
  node_id TEXT NOT NULL REFERENCES plan_nodes(id),
  kind TEXT NOT NULL CHECK (kind IN ('task', 'progress')),
  body TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (council, node_id, kind)
);
CREATE TABLE IF NOT EXISTS desk_filings (
  id TEXT PRIMARY KEY,
  council TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('decision', 'promise', 'lesson', 'next_owner')),
  body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS debate_effects (
  id TEXT PRIMARY KEY,
  council TEXT NOT NULL,
  task_kind TEXT NOT NULL,
  changed INTEGER NOT NULL,
  survived INTEGER NOT NULL,
  proved_right INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS council_names (
  name TEXT PRIMARY KEY
);
INSERT OR IGNORE INTO council_names (name) VALUES
  ('ceo'), ('office'), ('product'), ('design'), ('architect'), ('engineering'),
  ('qa-release'), ('ai-council'), ('growth'), ('money'), ('legal-safety'),
  ('ops-support'), ('inspector');
CREATE VIEW IF NOT EXISTS v_debate_effect AS
SELECT council_names.name AS council,
       COALESCE(SUM(debate_effects.changed), 0) AS changed,
       COALESCE(SUM(debate_effects.survived), 0) AS survived,
       COALESCE(SUM(debate_effects.proved_right), 0) AS proved_right
FROM council_names
LEFT JOIN debate_effects ON debate_effects.council = council_names.name
GROUP BY council_names.name;
CREATE TABLE IF NOT EXISTS debate_positions (
  turn_id TEXT NOT NULL,
  council TEXT NOT NULL,
  seat TEXT NOT NULL,
  stage1_position TEXT NOT NULL,
  stage3_position TEXT NOT NULL,
  PRIMARY KEY (turn_id, seat)
);
CREATE TABLE IF NOT EXISTS owner_term_targets (
  heard TEXT NOT NULL,
  target TEXT NOT NULL,
  PRIMARY KEY (heard, target)
);
CREATE TABLE IF NOT EXISTS owner_waiting (
  id TEXT PRIMARY KEY,
  needed_by TEXT,
  created_at TEXT NOT NULL,
  recommendation TEXT NOT NULL
);
CREATE VIEW IF NOT EXISTS v_owner_batch AS
SELECT id, needed_by, created_at, recommendation
FROM owner_waiting
ORDER BY (needed_by IS NULL), needed_by, created_at;
CREATE TABLE IF NOT EXISTS loop_cursors (
  loop_id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS key_registry (
  id TEXT PRIMARY KEY,
  proves_as TEXT,
  proved_at TEXT
);
INSERT OR IGNORE INTO owner_term_targets (heard, target) VALUES
  ('handle it', 'do everything in the studio space'),
  ('handle it', 'bring the owner-only step as a card'),
  ('fix it', 'do everything in the studio space'),
  ('fix it', 'bring the owner-only step as a card'),
  ('just do it', 'do everything in the studio space'),
  ('just do it', 'bring the owner-only step as a card'),
  ('clean it up', 'do everything in the studio space'),
  ('clean it up', 'bring the owner-only step as a card'),
  ('all the bots', 'apply a rule to each'),
  ('all the bots', 'report on all'),
  ('all the bots', 'wake all now'),
  ('the fleet', 'apply a rule to each'),
  ('the fleet', 'report on all'),
  ('the fleet', 'wake all now'),
  ('my Drive', 'name the one chosen'),
  ('my Drive', 'search covers all'),
  ('my computer', 'name the one chosen'),
  ('my computer', 'search covers all'),
  ('through the computer', 'name the one chosen'),
  ('through the computer', 'search covers all'),
  ('check my email', 'read every inbox'),
  ('check my email', 'name each inbox read'),
  ('check my email', 'name each inbox unread'),
  ('signed in', 'check the claim live'),
  ('signed in', 'name the account'),
  ('the keys', 'public key'),
  ('the keys', 'service key'),
  ('the keys', 'secret'),
  ('the keys', 'database password'),
  ('delete those', 'pause'),
  ('delete those', 'never remove unless he says remove'),
  ('done', 'the done_when test passed');
