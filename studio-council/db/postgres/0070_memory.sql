create schema if not exists memory;

create table memory.items (
  id uuid primary key default gen_random_uuid(),
  body text not null,
  scope text not null default 'studio' check (scope in ('owner', 'studio', 'app', 'tenant')),
  tenant_id uuid,
  app_slug text,
  role text,
  task_kind text,
  trust text not null default 'unproven' check (trust in ('proven', 'unproven', 'quarantined')),
  owner text,
  review_by timestamptz,
  source_event uuid,
  uses int not null default 0,
  last_used timestamptz,
  embedding_model text,
  valid_to timestamptz
);

create table memory.recall_golden (
  question text primary key,
  answer text not null
);

create function memory.recall(query text, tenant uuid default null) returns setof text
language sql stable as $$
  select body from memory.items
  where valid_to is null
    and (tenant is null or tenant_id = tenant)
    and position(lower(query) in lower(body)) > 0
  order by uses desc, id
  limit 5
$$;
