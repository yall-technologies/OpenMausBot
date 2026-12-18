set lock_timeout = '5s';

alter table memory.items add column source text;
alter table memory.items add column node_id uuid;
alter table memory.items add column kind text;
alter table memory.items add column parent_id uuid;
create index memory_items_open on memory.items (scope, tenant_id, app_slug) where valid_to is null;

create function memory.require_owner_source() returns trigger
language plpgsql as $$
begin
  if new.owner is null or new.source is null then
    raise exception 'a memory row needs an owner and a source';
  end if;
  return new;
end $$;
create trigger memory_owner_source before insert on memory.items
for each row execute function memory.require_owner_source();

drop function memory.recall(text, uuid);
create function memory.recall(query text, tenant uuid default null, want_kind text default null, want_parent uuid default null)
returns setof text language sql stable as $$
  select body from memory.items
  where valid_to is null
    and (tenant is null or tenant_id = tenant)
    and (want_kind is null or memory.items.kind = want_kind)
    and (want_parent is null or parent_id = want_parent)
    and position(lower(query) in lower(body)) > 0
  order by uses desc, id
  limit 5
$$;

create schema platform_api;
create table platform.people (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  name text not null
);
create view platform_api.people with (security_invoker = true) as
  select id, name from platform.people;
alter default privileges in schema platform_api revoke execute on functions from public;
create function platform_api.ping() returns int language sql as $$ select 1 $$;

create schema studio_api;
create function studio_api.ready() returns int language sql as $$ select 1 $$;
alter default privileges in schema studio_api revoke execute on functions from public;

do $$ begin create role studio_worker nologin; exception when duplicate_object then null; end $$;
grant usage on schema studio_api to studio_worker;
grant execute on function studio_api.ready() to studio_worker;

create function platform.provision_app(slug text) returns void
language plpgsql as $$
declare
  schema_name text;
  role_name text;
begin
  if slug !~ '^[a-z0-9]{3,40}$' then
    raise exception 'bad slug';
  end if;
  schema_name := 'app_' || slug;
  role_name := 'app_' || slug || '_rt';
  execute format('create schema %I', schema_name);
  begin
    execute format('create role %I nologin', role_name);
  exception when duplicate_object then null;
  end;
  execute format('grant usage on schema %I to %I', schema_name, role_name);
  execute format('grant usage on schema platform_api to %I', role_name);
  execute format('grant execute on all functions in schema platform_api to %I', role_name);
end $$;

create function platform.with_app(user_id uuid) returns setof text
language plpgsql as $$
begin
  perform set_config('request.jwt.claim.sub', user_id::text, true);
  return query select body from platform.notes;
end $$;

create function platform.missing_classes() returns setof text
language sql stable as $$
  select n.nspname || '.' || c.relname
  from pg_class c
  join pg_namespace n on n.oid = c.relnamespace
  where n.nspname like 'app_%' and c.relkind = 'r'
    and not exists (
      select 1 from platform.data_classes d
      where d.schema_name = n.nspname and d.table_name = c.relname
    )
$$;
