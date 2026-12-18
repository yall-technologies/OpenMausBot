create schema if not exists studio;

create table studio.event_kinds (
  kind text primary key
);
insert into studio.event_kinds (kind) values ('state'), ('note');

create table studio.events (
  seq bigint generated always as identity,
  id uuid not null unique,
  stream text not null,
  stream_seq int not null,
  kind text not null references studio.event_kinds(kind),
  tenant_id uuid,
  app_slug text,
  actor text not null,
  payload jsonb not null default '{}',
  blob_path text,
  blob_sha256 text,
  causation_id uuid,
  correlation_id uuid not null,
  occurred_at timestamptz not null,
  recorded_at timestamptz not null default now(),
  primary key (seq),
  unique (stream, stream_seq)
);

create table studio.event_state (
  id uuid primary key references studio.events(id),
  kind text not null
);

create function studio.append_event(
  event_id uuid, stream text, stream_seq int, kind text, actor text, payload jsonb, correlation_id uuid, occurred_at timestamptz
) returns void language plpgsql as $$
begin
  insert into studio.events (id, stream, stream_seq, kind, actor, payload, correlation_id, occurred_at)
  values (event_id, stream, stream_seq, kind, actor, payload, correlation_id, occurred_at)
  on conflict (id) do nothing;
  if found then
    insert into studio.event_state (id, kind) values (event_id, kind);
  end if;
end $$;

create table studio.effects (
  key text primary key,
  kind text not null,
  request jsonb not null,
  result jsonb,
  done_at timestamptz
);

create table studio.effect_acts (
  key text primary key,
  n int not null
);

create function studio.effect_once(effect_key text, kind text, request jsonb, result jsonb)
returns jsonb language plpgsql as $$
declare
  stored jsonb;
begin
  insert into studio.effects (key, kind, request, result, done_at)
  values (effect_key, kind, request, result, clock_timestamp())
  on conflict (key) do nothing;
  if found then
    insert into studio.effect_acts (key, n) values (effect_key, 1);
    return result;
  end if;
  select studio.effects.result into stored from studio.effects where key = effect_key;
  return stored;
end $$;

create table studio.workers (
  user_id uuid primary key,
  last_seen timestamptz not null
);

create function studio.claim_worker(worker uuid) returns timestamptz
language plpgsql as $$
declare
  seen timestamptz := clock_timestamp();
begin
  insert into studio.workers (user_id, last_seen) values (worker, seen)
  on conflict (user_id) do update set last_seen = excluded.last_seen;
  return seen;
end $$;
