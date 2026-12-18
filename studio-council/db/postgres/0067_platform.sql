create schema if not exists auth;
create schema if not exists platform;

create or replace function auth.uid() returns uuid
language sql stable as $$
  select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid
$$;

create table platform.tenants (
  id uuid primary key default gen_random_uuid(),
  kind text not null check (kind in ('person', 'barn', 'business')),
  name text not null,
  created_at timestamptz not null default now()
);

create table platform.tenant_members (
  tenant_id uuid not null references platform.tenants(id),
  user_id uuid not null,
  role text not null check (role in ('owner', 'manager', 'member')),
  primary key (tenant_id, user_id)
);
create index tenant_members_user on platform.tenant_members (user_id, tenant_id);

create or replace function platform.my_tenants() returns uuid[]
language sql stable security definer set search_path = '' as $$
  select coalesce(array_agg(tenant_id), '{}')
  from platform.tenant_members
  where user_id = (select auth.uid())
$$;

create table platform.notes (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references platform.tenants(id),
  body text not null
);
create index notes_tenant on platform.notes (tenant_id);
alter table platform.notes enable row level security;
alter table platform.notes force row level security;
create policy notes_tenant on platform.notes
  using (tenant_id = any ((select platform.my_tenants())::uuid[]));

create table platform.apps (
  slug text primary key,
  schema_name text not null,
  runtime_role text not null,
  subdomain text,
  state text not null,
  adds_to text[] not null default '{}',
  created_at timestamptz not null default now()
);

create table platform.data_classes (
  schema_name text not null,
  table_name text not null,
  class text not null check (class in ('private', 'reference', 'learned')),
  primary key (schema_name, table_name)
);

do $$
begin
  create role tenant_reader nologin;
exception when duplicate_object then null;
end $$;
grant usage on schema platform, auth to tenant_reader;
grant select on platform.notes, platform.tenant_members to tenant_reader;
grant execute on function platform.my_tenants() to tenant_reader;
grant execute on function auth.uid() to tenant_reader;

create schema app_alpha;
create schema app_beta;
create schema lockbox;
create schema yalls_id;
create table app_alpha.secret (id int primary key, body text);
create table app_beta.secret (id int primary key, body text);
create table lockbox.secret (id int primary key, body text);
create table yalls_id.secret (id int primary key, body text);
insert into app_beta.secret values (1, 'beta');
insert into lockbox.secret values (1, 'locked');
insert into yalls_id.secret values (1, 'identity');

do $$
begin
  create role app_alpha_rt nologin;
exception when duplicate_object then null;
end $$;
grant usage on schema app_alpha to app_alpha_rt;
grant select on app_alpha.secret to app_alpha_rt;
