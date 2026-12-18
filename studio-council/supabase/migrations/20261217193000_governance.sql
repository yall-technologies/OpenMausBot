-- Supabase Postgres for the llm council project.
-- Apply in the SQL editor. Do not run the .sqlite.sql file here.
-- Service role bypasses RLS. anon and authenticated get nothing on these tables.

CREATE TABLE IF NOT EXISTS spend_ledger (
  id TEXT PRIMARY KEY,
  virtual_key_id TEXT NOT NULL,
  council_key TEXT NOT NULL,
  model TEXT,
  prompt_tokens INTEGER NOT NULL,
  completion_tokens INTEGER NOT NULL,
  usd DOUBLE PRECISION NOT NULL,
  day TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS spend_ledger_day ON spend_ledger(virtual_key_id, day);

CREATE TABLE IF NOT EXISTS council_handoffs (
  handoff_id TEXT PRIMARY KEY,
  item_id TEXT,
  from_council TEXT NOT NULL,
  from_key_id TEXT NOT NULL,
  to_council TEXT NOT NULL,
  to_key_id TEXT NOT NULL,
  task_packet TEXT,
  status TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  "timestamp" TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS council_handoffs_item ON council_handoffs(item_id);

CREATE TABLE IF NOT EXISTS turn_capture (
  id TEXT PRIMARY KEY,
  item_id TEXT,
  council_key TEXT NOT NULL,
  virtual_key_id TEXT,
  handoff_id TEXT,
  prompt TEXT,
  response TEXT,
  reasoning TEXT,
  distill_to_super_agent BOOLEAN NOT NULL DEFAULT TRUE,
  phoenix_trace_id TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO schema_migrations (id, applied_at)
VALUES ('20261217193000_governance', now())
ON CONFLICT (id) DO NOTHING;

DO $$
DECLARE t TEXT;
BEGIN
  FOREACH t IN ARRAY ARRAY['spend_ledger', 'council_handoffs', 'turn_capture']
  LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('REVOKE ALL ON TABLE %I FROM anon', t);
    EXECUTE format('REVOKE ALL ON TABLE %I FROM authenticated', t);
  END LOOP;
END $$;
