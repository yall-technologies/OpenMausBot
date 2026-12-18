# Supabase catalog — project `uxxmypyhbkcrufnzwcum` ("LLM Council")

- Generated: 2026-12-17 ~18:00 MT by Systems executor, read-only via Supabase MCP `execute_sql` (exact `COUNT(*)` per table).
- Project URL: `https://uxxmypyhbkcrufnzwcum.supabase.co` · Org: mysuperandyh-ai (Pro) · Region: us-east-1 · Postgres 17.
- Purpose (Kinnon t716u): full index/catalog so the council can add, update and improve the schema itself. **No migrations were applied; nothing in the database was changed.**
- Contains no secrets. Row contents (emails, tokens, hashes) are not included, counts only.

## 1. Summary index

| Schema | Tables | Rows (exact) | Notes |
|---|---:|---:|---|
| auth | 27 | 85 | Supabase Auth (0 users) |
| council | 14 | 7 | Council site backend (issues, runs, seats, owners, api_keys) |
| cron | 2 | 10192 | pg_cron jobs + run history |
| extensions | 2 | 949 | pg_stat_statements views |
| memory | 3 | 10 | Council memory store |
| net | 2 | 0 | pg_net |
| public | 7 | 104 | App tables for the council site/gateway |
| realtime | 3 | 101 | Supabase Realtime |
| storage | 10 | 84 | Supabase Storage (empty) |
| supabase_migrations | 1 | 5 | Applied migration history |
| vault | 2 | 0 | Supabase Vault (0 secrets) |

- App schemas (public + council + memory): **24 tables, 121 rows**.
- Cron jobs: **1** — `council-tick`, schedule `* * * * *`, command `select council.send_tick()`, active. Run history: 10,192 runs, all succeeded; latest 2026-12-18 00:58 UTC (2026-12-17 17:58 MT).
- Extensions: pg_cron 1.6.4, pg_net 0.20.4, pg_stat_statements 1.11, pgcrypto 1.3, plpgsql 1.0, supabase_vault 0.3.2, uuid-ossp 1.1, vector 0.8.2.
- Applied migrations (`supabase_migrations.schema_migrations`): 20261210230000 foundation; 20261210230100 scheduler; 20261210230200 seed_rules; 20261212212007 andy_gateway_council_memory; 20261212212106 grant_council_site_gateway_tables.
- Custom functions: `council.send_tick()` (security definer), `memory.events_are_append_only()` (trigger), `memory.log(...)`, `memory.replace_item(...)`, `memory.search(...)`. Other public functions belong to the `vector` extension.
- App triggers: 1 — `memory.events_no_update` (BEFORE DELETE OR UPDATE, enforces append-only).
- RLS: enabled on all 24 app tables. **No RLS policies exist on any app table**, so anon/authenticated get no rows through RLS; only roles that bypass RLS (service_role / table owner) can read or write.
- Grants: every `public.*` app table grants ALL to anon, authenticated and service_role (access is still gated by RLS with no policies). `council.*` and `memory.*` tables grant nothing to anon/authenticated.

### Table index (app schemas)

| Table | Rows | RLS | Columns |
|---|---:|---|---:|
| council.agent_tokens | 0 | on | 6 |
| council.api_keys | 0 | on | 9 |
| council.issues | 0 | on | 8 |
| council.login_attempts | 3 | on | 4 |
| council.messages | 0 | on | 7 |
| council.model_prices | 0 | on | 5 |
| council.owner_invites | 3 | on | 4 |
| council.owners | 0 | on | 4 |
| council.runs | 0 | on | 25 |
| council.seats | 0 | on | 12 |
| council.sessions | 0 | on | 6 |
| council.settings | 1 | on | 3 |
| council.steps | 0 | on | 19 |
| council.tick_nonces | 0 | on | 3 |
| memory.events | 0 | on | 6 |
| memory.items | 10 | on | 15 |
| memory.projects | 0 | on | 7 |
| public.council_rounds | 20 | on | 9 |
| public.council_runs | 4 | on | 8 |
| public.council_votes | 71 | on | 6 |
| public.memories | 2 | on | 7 |
| public.messages | 4 | on | 6 |
| public.projects | 1 | on | 3 |
| public.threads | 2 | on | 4 |

## 2. Table-by-table catalog (app schemas)

### council.agent_tokens

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| label | text | NO |  |
| token_hash | text | NO |  |
| created_at | timestamp with time zone | NO | `now()` |
| last_used_at | timestamp with time zone | YES |  |
| revoked_at | timestamp with time zone | YES |  |

Constraints:
- agent_tokens_label_check: `CHECK (((length(label) >= 1) AND (length(label) <= 60)))`
- agent_tokens_pkey: `PRIMARY KEY (id)`
- agent_tokens_token_hash_key: `UNIQUE (token_hash)`

Indexes:
- `CREATE UNIQUE INDEX agent_tokens_pkey ON council.agent_tokens USING btree (id)`
- `CREATE UNIQUE INDEX agent_tokens_token_hash_key ON council.agent_tokens USING btree (token_hash)`

### council.api_keys

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| label | text | NO |  |
| base_url | text | NO | `'https://ollama.com'::text` |
| secret_id | uuid | NO |  |
| hint | text | NO | `''::text` |
| max_concurrency | integer | NO | `3` |
| last_ok_at | timestamp with time zone | YES |  |
| last_error | text | YES |  |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- api_keys_label_check: `CHECK (((length(label) >= 1) AND (length(label) <= 60)))`
- api_keys_label_key: `UNIQUE (label)`
- api_keys_max_concurrency_check: `CHECK (((max_concurrency >= 1) AND (max_concurrency <= 20)))`
- api_keys_pkey: `PRIMARY KEY (id)`

Indexes:
- `CREATE UNIQUE INDEX api_keys_label_key ON council.api_keys USING btree (label)`
- `CREATE UNIQUE INDEX api_keys_pkey ON council.api_keys USING btree (id)`

### council.issues

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| project_id | uuid | NO |  |
| title | text | NO |  |
| status | text | NO | `'new'::text` |
| goal | text | NO | `''::text` |
| done_when | jsonb | NO | `'[]'::jsonb` |
| created_at | timestamp with time zone | NO | `now()` |
| updated_at | timestamp with time zone | NO | `now()` |

Constraints:
- issues_pkey: `PRIMARY KEY (id)`
- issues_project_id_fkey: `FOREIGN KEY (project_id) REFERENCES memory.projects(id)`
- issues_status_check: `CHECK ((status = ANY (ARRAY['new'::text, 'sharpened'::text, 'planned'::text, 'building'::text, 'checking'::text, 'done'::text, 'stuck'::text])))`
- issues_title_check: `CHECK (((length(title) >= 1) AND (length(title) <= 200)))`

Indexes:
- `CREATE UNIQUE INDEX issues_pkey ON council.issues USING btree (id)`
- `CREATE INDEX issues_project_idx ON council.issues USING btree (project_id, updated_at DESC)`

### council.login_attempts

Rows: 3 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | bigint | NO |  |
| email | text | NO |  |
| ok | boolean | NO |  |
| at | timestamp with time zone | NO | `now()` |

Constraints:
- login_attempts_pkey: `PRIMARY KEY (id)`

Indexes:
- `CREATE INDEX login_attempts_idx ON council.login_attempts USING btree (email, at)`
- `CREATE UNIQUE INDEX login_attempts_pkey ON council.login_attempts USING btree (id)`

### council.messages

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| issue_id | uuid | NO |  |
| role | text | NO |  |
| mode | text | NO | `'quick'::text` |
| content | text | NO |  |
| run_id | uuid | YES |  |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- messages_issue_id_fkey: `FOREIGN KEY (issue_id) REFERENCES council.issues(id)`
- messages_mode_check: `CHECK ((mode = ANY (ARRAY['quick'::text, 'council'::text, 'note'::text])))`
- messages_pkey: `PRIMARY KEY (id)`
- messages_role_check: `CHECK ((role = ANY (ARRAY['user'::text, 'assistant'::text, 'system'::text])))`
- messages_run_id_fkey: `FOREIGN KEY (run_id) REFERENCES council.runs(id)`

Indexes:
- `CREATE INDEX messages_issue_idx ON council.messages USING btree (issue_id, created_at)`
- `CREATE UNIQUE INDEX messages_pkey ON council.messages USING btree (id)`

### council.model_prices

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| model | text | NO |  |
| input_per_m | numeric | NO |  |
| output_per_m | numeric | NO |  |
| source | text | NO | `''::text` |
| updated_at | timestamp with time zone | NO | `now()` |

Constraints:
- model_prices_pkey: `PRIMARY KEY (model)`

Indexes:
- `CREATE UNIQUE INDEX model_prices_pkey ON council.model_prices USING btree (model)`

### council.owner_invites

Rows: 3 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| email | text | NO |  |
| expires_at | timestamp with time zone | NO |  |
| used_at | timestamp with time zone | YES |  |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- owner_invites_email_check: `CHECK ((email = lower(email)))`
- owner_invites_pkey: `PRIMARY KEY (email)`

Indexes:
- `CREATE UNIQUE INDEX owner_invites_pkey ON council.owner_invites USING btree (email)`

### council.owners

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| email | text | NO |  |
| password_hash | text | NO |  |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- owners_email_check: `CHECK ((email = lower(email)))`
- owners_pkey: `PRIMARY KEY (id)`

Indexes:
- `CREATE UNIQUE INDEX owners_email_idx ON council.owners USING btree (email)`
- `CREATE UNIQUE INDEX owners_pkey ON council.owners USING btree (id)`

### council.runs

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| issue_id | uuid | NO |  |
| mode | text | NO |  |
| status | text | NO | `'queued'::text` |
| stage | text | NO | `'queued'::text` |
| round | integer | NO | `1` |
| question | text | NO |  |
| brief | jsonb | NO | `'{}'::jsonb` |
| evidence | jsonb | NO | `'{}'::jsonb` |
| verdict | text | NO | `''::text` |
| judge | jsonb | NO | `'{}'::jsonb` |
| score | numeric | YES |  |
| open_gaps | jsonb | NO | `'[]'::jsonb` |
| stop_reason | text | NO | `''::text` |
| cost_usd | numeric | NO | `0` |
| tokens_in | bigint | NO | `0` |
| tokens_out | bigint | NO | `0` |
| budget_usd | numeric | NO | `2` |
| max_rounds | integer | NO | `3` |
| error | text | YES |  |
| lock_id | uuid | YES |  |
| locked_until | timestamp with time zone | YES |  |
| created_at | timestamp with time zone | NO | `now()` |
| updated_at | timestamp with time zone | NO | `now()` |
| finished_at | timestamp with time zone | YES |  |

Constraints:
- runs_issue_id_fkey: `FOREIGN KEY (issue_id) REFERENCES council.issues(id)`
- runs_mode_check: `CHECK ((mode = ANY (ARRAY['quick'::text, 'council'::text])))`
- runs_pkey: `PRIMARY KEY (id)`
- runs_status_check: `CHECK ((status = ANY (ARRAY['queued'::text, 'running'::text, 'waiting_user'::text, 'done'::text, 'failed'::text, 'stopped'::text])))`

Indexes:
- `CREATE INDEX runs_active_idx ON council.runs USING btree (updated_at) WHERE (status = ANY (ARRAY['queued'::text, 'running'::text]))`
- `CREATE INDEX runs_issue_idx ON council.runs USING btree (issue_id, created_at DESC)`
- `CREATE UNIQUE INDEX runs_pkey ON council.runs USING btree (id)`

### council.seats

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| role | text | NO |  |
| name | text | NO |  |
| lens | text | NO | `''::text` |
| model | text | NO |  |
| api_key_id | uuid | YES |  |
| think | text | NO | `'default'::text` |
| blind | boolean | NO | `false` |
| enabled | boolean | NO | `true` |
| sort | integer | NO | `0` |
| created_at | timestamp with time zone | NO | `now()` |
| updated_at | timestamp with time zone | NO | `now()` |

Constraints:
- seats_api_key_id_fkey: `FOREIGN KEY (api_key_id) REFERENCES council.api_keys(id)`
- seats_name_check: `CHECK (((length(name) >= 1) AND (length(name) <= 60)))`
- seats_pkey: `PRIMARY KEY (id)`
- seats_role_check: `CHECK ((role = ANY (ARRAY['advisor'::text, 'chairman'::text, 'judge'::text, 'utility'::text])))`
- seats_think_check: `CHECK ((think = ANY (ARRAY['default'::text, 'off'::text, 'on'::text, 'low'::text, 'medium'::text, 'high'::text])))`

Indexes:
- `CREATE UNIQUE INDEX seats_pkey ON council.seats USING btree (id)`

### council.sessions

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| owner_id | uuid | NO |  |
| token_hash | text | NO |  |
| created_at | timestamp with time zone | NO | `now()` |
| expires_at | timestamp with time zone | NO |  |
| last_seen_at | timestamp with time zone | NO | `now()` |

Constraints:
- sessions_owner_id_fkey: `FOREIGN KEY (owner_id) REFERENCES council.owners(id)`
- sessions_pkey: `PRIMARY KEY (id)`
- sessions_token_hash_key: `UNIQUE (token_hash)`

Indexes:
- `CREATE UNIQUE INDEX sessions_pkey ON council.sessions USING btree (id)`
- `CREATE UNIQUE INDEX sessions_token_hash_key ON council.sessions USING btree (token_hash)`

### council.settings

Rows: 1 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| key | text | NO |  |
| value | jsonb | NO |  |
| updated_at | timestamp with time zone | NO | `now()` |

Constraints:
- settings_pkey: `PRIMARY KEY (key)`

Indexes:
- `CREATE UNIQUE INDEX settings_pkey ON council.settings USING btree (key)`

### council.steps

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| run_id | uuid | NO |  |
| round | integer | NO |  |
| stage | text | NO |  |
| seat_key | text | NO | `''::text` |
| seat_name | text | NO | `''::text` |
| model | text | NO | `''::text` |
| status | text | NO | `'pending'::text` |
| output | text | NO | `''::text` |
| parsed | jsonb | NO | `'{}'::jsonb` |
| tokens_in | integer | NO | `0` |
| tokens_out | integer | NO | `0` |
| cost_usd | numeric | NO | `0` |
| ms | integer | NO | `0` |
| attempt | integer | NO | `0` |
| error | text | YES |  |
| started_at | timestamp with time zone | YES |  |
| finished_at | timestamp with time zone | YES |  |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- steps_pkey: `PRIMARY KEY (id)`
- steps_run_id_fkey: `FOREIGN KEY (run_id) REFERENCES council.runs(id)`
- steps_run_id_round_stage_seat_key_key: `UNIQUE (run_id, round, stage, seat_key)`
- steps_status_check: `CHECK ((status = ANY (ARRAY['pending'::text, 'running'::text, 'done'::text, 'failed'::text, 'skipped'::text])))`

Indexes:
- `CREATE UNIQUE INDEX steps_pkey ON council.steps USING btree (id)`
- `CREATE UNIQUE INDEX steps_run_id_round_stage_seat_key_key ON council.steps USING btree (run_id, round, stage, seat_key)`
- `CREATE INDEX steps_run_idx ON council.steps USING btree (run_id, created_at)`

### council.tick_nonces

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| nonce | uuid | NO | `gen_random_uuid()` |
| created_at | timestamp with time zone | NO | `now()` |
| used_at | timestamp with time zone | YES |  |

Constraints:
- tick_nonces_pkey: `PRIMARY KEY (nonce)`

Indexes:
- `CREATE UNIQUE INDEX tick_nonces_pkey ON council.tick_nonces USING btree (nonce)`

### memory.events

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | bigint | NO |  |
| at | timestamp with time zone | NO | `now()` |
| actor | text | NO | `'system'::text` |
| kind | text | NO |  |
| ref | text | NO | `''::text` |
| detail | jsonb | NO | `'{}'::jsonb` |

Constraints:
- events_pkey: `PRIMARY KEY (id)`

Indexes:
- `CREATE UNIQUE INDEX events_pkey ON memory.events USING btree (id)`

Triggers:
- `CREATE TRIGGER events_no_update BEFORE DELETE OR UPDATE ON memory.events FOR EACH ROW EXECUTE FUNCTION memory.events_are_append_only()`

### memory.items

Rows: 10 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| project_id | uuid | YES |  |
| kind | text | NO |  |
| title | text | NO |  |
| body | text | NO | `''::text` |
| source | text | NO | `''::text` |
| status | text | NO | `'active'::text` |
| score | integer | NO | `0` |
| valid_from | timestamp with time zone | NO | `now()` |
| valid_to | timestamp with time zone | YES |  |
| replaces | uuid | YES |  |
| origin_run | uuid | YES |  |
| created_by | text | NO | `'owner'::text` |
| created_at | timestamp with time zone | NO | `now()` |
| fts | tsvector (generated) | YES |  |

Constraints:
- items_kind_check: `CHECK ((kind = ANY (ARRAY['core'::text, 'rule'::text, 'fact'::text, 'decision'::text, 'lesson'::text])))`
- items_pkey: `PRIMARY KEY (id)`
- items_project_id_fkey: `FOREIGN KEY (project_id) REFERENCES memory.projects(id)`
- items_replaces_fkey: `FOREIGN KEY (replaces) REFERENCES memory.items(id)`
- items_status_check: `CHECK ((status = ANY (ARRAY['proposed'::text, 'active'::text, 'retired'::text])))`
- items_title_check: `CHECK (((length(title) >= 1) AND (length(title) <= 200)))`

Indexes:
- `CREATE INDEX items_current_idx ON memory.items USING btree (project_id, kind) WHERE ((status = 'active'::text) AND (valid_to IS NULL))`
- `CREATE INDEX items_fts_idx ON memory.items USING gin (fts)`
- `CREATE UNIQUE INDEX items_pkey ON memory.items USING btree (id)`
- `CREATE INDEX items_proposed_idx ON memory.items USING btree (created_at) WHERE (status = 'proposed'::text)`

### memory.projects

Rows: 0 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| slug | text | NO |  |
| name | text | NO |  |
| summary | text | NO | `''::text` |
| status | text | NO | `'active'::text` |
| created_at | timestamp with time zone | NO | `now()` |
| updated_at | timestamp with time zone | NO | `now()` |

Constraints:
- projects_name_check: `CHECK (((length(name) >= 1) AND (length(name) <= 120)))`
- projects_pkey: `PRIMARY KEY (id)`
- projects_slug_check: `CHECK ((slug ~ '^[a-z0-9][a-z0-9-]{0,62}$'::text))`
- projects_slug_key: `UNIQUE (slug)`
- projects_status_check: `CHECK ((status = ANY (ARRAY['active'::text, 'archived'::text])))`

Indexes:
- `CREATE UNIQUE INDEX projects_pkey ON memory.projects USING btree (id)`
- `CREATE UNIQUE INDEX projects_slug_key ON memory.projects USING btree (slug)`

### public.council_rounds

Rows: 20 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| run_id | uuid | NO |  |
| round | integer | NO |  |
| stage | text | NO |  |
| seat | text | NO | `''::text` |
| label | text | NO | `''::text` |
| body | text | NO | `''::text` |
| meta | jsonb | NO | `'{}'::jsonb` |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- council_rounds_pkey: `PRIMARY KEY (id)`
- council_rounds_round_check: `CHECK (((round >= 1) AND (round <= 5)))`
- council_rounds_run_id_fkey: `FOREIGN KEY (run_id) REFERENCES council_runs(id)`
- council_rounds_stage_check: `CHECK ((stage = ANY (ARRAY['draft'::text, 'critique'::text, 'revise'::text, 'vote'::text, 'synthesis'::text])))`

Indexes:
- `CREATE UNIQUE INDEX council_rounds_pkey ON public.council_rounds USING btree (id)`
- `CREATE INDEX council_rounds_run_idx ON public.council_rounds USING btree (run_id, round)`

Grants: anon: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; authenticated: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; service_role: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE

### public.council_runs

Rows: 4 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| thread_id | uuid | YES |  |
| request_id | text | NO | `''::text` |
| model | text | NO |  |
| route | text | NO |  |
| finish_reason | text | NO | `''::text` |
| winner_seat | text | NO | `''::text` |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- council_runs_pkey: `PRIMARY KEY (id)`
- council_runs_route_check: `CHECK ((route = ANY (ARRAY['council'::text, 'fast'::text])))`
- council_runs_thread_id_fkey: `FOREIGN KEY (thread_id) REFERENCES threads(id)`

Indexes:
- `CREATE UNIQUE INDEX council_runs_pkey ON public.council_runs USING btree (id)`

Grants: anon: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; authenticated: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; service_role: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE

### public.council_votes

Rows: 71 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| run_id | uuid | NO |  |
| voter_seat | text | NO |  |
| target_seat | text | NO |  |
| score | numeric | NO |  |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- council_votes_no_self_vote: `CHECK ((voter_seat <> target_seat))`
- council_votes_pkey: `PRIMARY KEY (id)`
- council_votes_run_id_fkey: `FOREIGN KEY (run_id) REFERENCES council_runs(id)`

Indexes:
- `CREATE UNIQUE INDEX council_votes_pkey ON public.council_votes USING btree (id)`
- `CREATE INDEX council_votes_run_idx ON public.council_votes USING btree (run_id)`

Grants: anon: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; authenticated: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; service_role: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE

### public.memories

Rows: 2 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| project_id | uuid | YES |  |
| scope | text | NO |  |
| title | text | NO | `''::text` |
| body | text | NO | `''::text` |
| embedding | vector | YES |  |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- memories_pkey: `PRIMARY KEY (id)`
- memories_project_id_fkey: `FOREIGN KEY (project_id) REFERENCES projects(id)`
- memories_scope_check: `CHECK ((scope = ANY (ARRAY['founder'::text, 'project'::text])))`
- memories_scope_project: `CHECK ((((scope = 'founder'::text) AND (project_id IS NULL)) OR ((scope = 'project'::text) AND (project_id IS NOT NULL))))`

Indexes:
- `CREATE UNIQUE INDEX memories_pkey ON public.memories USING btree (id)`

Grants: anon: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; authenticated: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; service_role: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE

### public.messages

Rows: 4 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| thread_id | uuid | NO |  |
| role | text | NO |  |
| content | text | NO | `''::text` |
| model | text | NO | `''::text` |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- messages_pkey: `PRIMARY KEY (id)`
- messages_role_check: `CHECK ((role = ANY (ARRAY['user'::text, 'assistant'::text, 'system'::text, 'tool'::text])))`
- messages_thread_id_fkey: `FOREIGN KEY (thread_id) REFERENCES threads(id)`

Indexes:
- `CREATE UNIQUE INDEX messages_pkey ON public.messages USING btree (id)`
- `CREATE INDEX messages_thread_idx ON public.messages USING btree (thread_id, created_at)`

Grants: anon: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; authenticated: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; service_role: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE

### public.projects

Rows: 1 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| name | text | NO |  |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- projects_name_check: `CHECK (((length(name) >= 1) AND (length(name) <= 120)))`
- projects_pkey: `PRIMARY KEY (id)`

Indexes:
- `CREATE UNIQUE INDEX projects_pkey ON public.projects USING btree (id)`

Grants: anon: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; authenticated: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; service_role: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE

### public.threads

Rows: 2 · RLS: enabled

| Column | Type | Nullable | Default |
|---|---|---|---|
| id | uuid | NO | `gen_random_uuid()` |
| project_id | uuid | NO |  |
| title | text | NO | `''::text` |
| created_at | timestamp with time zone | NO | `now()` |

Constraints:
- threads_pkey: `PRIMARY KEY (id)`
- threads_project_id_fkey: `FOREIGN KEY (project_id) REFERENCES projects(id)`

Indexes:
- `CREATE UNIQUE INDEX threads_pkey ON public.threads USING btree (id)`
- `CREATE INDEX threads_project_idx ON public.threads USING btree (project_id, created_at)`

Grants: anon: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; authenticated: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; service_role: DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE

### Other schemas (Supabase-managed), tables and row counts

| Table | Kind | Rows |
|---|---|---:|
| auth.audit_log_entries | table | 0 |
| auth.custom_oauth_providers | table | 0 |
| auth.flow_state | table | 0 |
| auth.identities | table | 0 |
| auth.instances | table | 0 |
| auth.mfa_amr_claims | table | 0 |
| auth.mfa_challenges | table | 0 |
| auth.mfa_factors | table | 0 |
| auth.mfa_recovery_code_sets | table | 0 |
| auth.mfa_recovery_codes | table | 0 |
| auth.oauth_authorizations | table | 0 |
| auth.oauth_client_states | table | 0 |
| auth.oauth_clients | table | 0 |
| auth.oauth_consents | table | 0 |
| auth.one_time_tokens | table | 0 |
| auth.refresh_tokens | table | 0 |
| auth.saml_providers | table | 0 |
| auth.saml_relay_states | table | 0 |
| auth.schema_migrations | table | 85 |
| auth.scim_tokens | table | 0 |
| auth.scim_users | table | 0 |
| auth.sessions | table | 0 |
| auth.sso_domains | table | 0 |
| auth.sso_providers | table | 0 |
| auth.users | table | 0 |
| auth.webauthn_challenges | table | 0 |
| auth.webauthn_credentials | table | 0 |
| cron.job | table | 1 |
| cron.job_run_details | table | 10191 |
| extensions.pg_stat_statements | view | 948 |
| extensions.pg_stat_statements_info | view | 1 |
| net._http_response | table | 0 |
| net.http_request_queue | table | 0 |
| realtime.messages | partitioned | 0 |
| realtime.schema_migrations | table | 101 |
| realtime.subscription | table | 0 |
| storage.bucket_lifecycle_states | table | 0 |
| storage.buckets | table | 0 |
| storage.buckets_analytics | table | 0 |
| storage.buckets_vectors | table | 0 |
| storage.lifecycle_abandoned_artifacts | table | 0 |
| storage.migrations | table | 84 |
| storage.objects | table | 0 |
| storage.s3_multipart_uploads | table | 0 |
| storage.s3_multipart_uploads_parts | table | 0 |
| storage.vector_indexes | table | 0 |
| supabase_migrations.schema_migrations | table | 5 |
| vault.decrypted_secrets | view | 0 |
| vault.secrets | table | 0 |

## 3. Comparison against the local migration files

Local files (Mac Studio `~/Desktop/AI/06_Projects/01_OpenMausBot/council/supabase/migrations/`):
- `20261217170000_idea_to_operation.sql` (226 lines)
- `20261217193000_governance.sql` (61 lines)

Neither migration is recorded in `supabase_migrations.schema_migrations`, and none of the new tables below exist yet. An earlier dry run of migration 1 inside BEGIN…ROLLBACK failed and was rolled back.

### 3a. Tables the migrations create

| Migration table (public) | Exists in uxxmypyhbkcrufnzwcum? | Status |
|---|---|---|
| schema_migrations (id text PK, applied_at) | No | Missing — safe to create |
| projects | **Yes, different shape** | **COLLISION** |
| wheel_seats | No | Missing |
| ripple_edges | No | Missing |
| items | No in public (memory.items exists, different shape and schema) | Missing in public |
| council_votes | **Yes, different shape** | **COLLISION** |
| decision_log | No | Missing |
| approvals | No | Missing |
| organizational_memory | No | Missing |
| part3_metrics | No | Missing |
| three_way_matches | No | Missing |
| guards_audit | No | Missing |
| spend_ledger | No | Missing |
| council_handoffs | No | Missing |
| turn_capture | No | Missing |

Also from migration 1: extension `vector` is already installed (0.8.2). The trigger function `items_no_skip()` and trigger `enforce_item_circle` do not exist yet. Policies `wheel_seats_read` and `ripple_edges_read` do not exist yet.

### 3b. Colliding tables — exact differences

**public.projects**

| | Existing (council site) | Migration `projects` |
|---|---|---|
| id | uuid PK default gen_random_uuid() | TEXT PK |
| name | text NOT NULL, CHECK length 1–120 | — (no name column) |
| goal | — | TEXT NOT NULL |
| roles, done_when, fixed_rules, cited_laws, money_caps, release_rules, proof_accounts | — | TEXT each |
| created_at | timestamptz NOT NULL default now() | timestamptz NOT NULL default now() |
| Rows | 1 | local SQLite: 1 |
| Referenced by | public.threads.project_id, public.memories.project_id (FK) | items.project_id (text) |

Because the existing table is kept by `IF NOT EXISTS`, `items.project_id TEXT REFERENCES projects(id)` fails: text vs uuid. This is the error seen in the dry run.

**public.council_votes**

| | Existing (council site) | Migration `council_votes` |
|---|---|---|
| Key | id uuid PK default gen_random_uuid() | vote_id TEXT PK |
| run_id | uuid NOT NULL FK → council_runs(id) | — |
| voter_seat / target_seat / score | text NN / text NN / numeric NN, CHECK voter_seat <> target_seat | — |
| item_id | — | TEXT FK → items(id) |
| council_key | — | TEXT NOT NULL |
| stage | — | TEXT NOT NULL CHECK in (stage0..stage4) |
| model_used, position, confidence, minority_objection, objection_refuted, stop_right_veto, latency_ms, phoenix_trace_id | — | present |
| created_at | timestamptz NOT NULL default now() | timestamptz NOT NULL default now() |
| Rows | 71 | local SQLite: 35 |

Next failure after projects would be `CREATE INDEX council_votes_item ON council_votes(item_id, stage)`, because those columns don't exist. The migration's RLS/REVOKE loop would also change grants on the existing site tables.

### 3c. Existing objects not in the migrations

- `public.threads` (2), `public.messages` (4), `public.memories` (2), `public.council_runs` (4), `public.council_rounds` (20), plus the existing `public.projects` (1) and `public.council_votes` (71).
- `council.*` (14 tables): agent_tokens, api_keys, issues, login_attempts, messages, model_prices, owner_invites, owners, runs, seats, sessions, settings, steps, tick_nonces. Function `council.send_tick()` and cron job `council-tick`.
- `memory.*` (3 tables): events (append-only trigger), items (10), projects. Functions `memory.log`, `memory.replace_item`, `memory.search`.

### 3d. Recommended clean integration path

**Recommended: new schema `wheel`** in this same project.
1. Apply the two migration files with objects created in `wheel` instead of `public` (for example `SET search_path = wheel, public;` after `CREATE SCHEMA wheel`, with the `vector` type resolved from public). Existing public/council/memory tables stay untouched.
2. Grant usage on `wheel` to service_role only; keep RLS as the migrations define it.
3. `supabase_sync.py` posts to `/rest/v1/<table>`, which PostgREST routes to `public` by default. To reach `wheel`, either add `Content-Profile: wheel` (writes) to the script and expose `wheel` in the API's exposed schemas, or create `public` views only if names don't clash (they do for projects and council_votes, so views are not a clean fix). The script change is small but needs approval.
4. The council can then add or improve tables in `wheel` and optionally link to `memory.*` / `council.*` later.

**Alternative: archive the existing public tables** (move public.projects, council_votes, threads, messages, memories, council_runs, council_rounds to e.g. `site_archive`), then apply migrations unchanged in public. Sync works with no script change, but anything in the existing site that reads those public tables could break.

Not recommended: altering the existing public.projects/council_votes in place — they have different keys and dependents.
