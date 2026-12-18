create extension if not exists pgcrypto;
create schema if not exists audit;

create table audit.ledger (
  seq bigint generated always as identity primary key,
  chain text not null,
  kind text not null,
  actor text not null,
  subject text not null,
  body jsonb not null,
  event_id uuid,
  at timestamptz not null default now(),
  prev_hash bytea not null,
  hash bytea not null
);

create function audit.refuse() returns trigger
language plpgsql as $$
begin
  raise exception 'audit.ledger cannot be edited';
end $$;

create trigger ledger_no_update before update on audit.ledger
for each row execute function audit.refuse();
create trigger ledger_no_delete before delete on audit.ledger
for each row execute function audit.refuse();
create trigger ledger_no_truncate before truncate on audit.ledger
for each statement execute function audit.refuse();

create function audit.append(chain text, kind text, actor text, subject text, body jsonb)
returns void language plpgsql as $$
declare
  prev bytea;
  moment timestamptz := clock_timestamp();
  moment_text text;
  digest bytea;
begin
  perform pg_advisory_xact_lock(hashtext(chain));
  select hash into prev from audit.ledger where audit.ledger.chain = append.chain order by seq desc limit 1;
  if prev is null then
    prev := '\x'::bytea;
  end if;
  moment_text := moment::text;
  digest := sha256(prev || convert_to(kind || actor || subject || body::text || moment_text, 'UTF8'));
  insert into audit.ledger (chain, kind, actor, subject, body, at, prev_hash, hash)
  values (chain, kind, actor, subject, body, moment, prev, digest);
end $$;

create function audit.verify(target text) returns boolean
language plpgsql as $$
declare
  rec record;
  prev bytea := '\x'::bytea;
  expect bytea;
begin
  for rec in select * from audit.ledger where chain = target order by seq loop
    expect := sha256(prev || convert_to(rec.kind || rec.actor || rec.subject || rec.body::text || rec.at::text, 'UTF8'));
    if rec.prev_hash <> prev or rec.hash <> expect then
      return false;
    end if;
    prev := rec.hash;
  end loop;
  return true;
end $$;

do $$ begin create role authenticated nologin; exception when duplicate_object then null; end $$;
do $$ begin create role service_role nologin; exception when duplicate_object then null; end $$;
revoke update, delete, truncate on audit.ledger from public, authenticated, service_role;
grant update, delete, truncate on audit.ledger to authenticated, service_role;
