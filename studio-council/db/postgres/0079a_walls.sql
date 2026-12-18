set lock_timeout = '5s';

do $$ begin create role anon nologin; exception when duplicate_object then null; end $$;
do $$ begin create role migrator nologin; exception when duplicate_object then null; end $$;

create table wheel.projects (id uuid primary key, name text not null);
create table wheel.wheel_seats (id uuid primary key, project_id uuid not null);
create table wheel.ripple_edges (id uuid primary key, from_seat int not null, to_seat int not null);
alter table wheel.projects enable row level security;
alter table wheel.wheel_seats enable row level security;
alter table wheel.ripple_edges enable row level security;
alter table wheel.projects force row level security;
alter table wheel.wheel_seats force row level security;
alter table wheel.ripple_edges force row level security;
revoke all on wheel.projects, wheel.wheel_seats, wheel.ripple_edges from public, anon;

create table platform.org_members (tenant_id uuid not null, user_id uuid not null, role text not null);
create table platform.barn_members (tenant_id uuid not null, user_id uuid not null, role text not null);
create table platform.group_members (tenant_id uuid not null, user_id uuid not null, role text not null);
create view platform.member_bridge as
  select tenant_id, user_id, role from platform.org_members
  union all select tenant_id, user_id, role from platform.barn_members
  union all select tenant_id, user_id, role from platform.group_members;

create table app_alpha.notes (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  body text not null
);
create index app_alpha_notes_tenant on app_alpha.notes (tenant_id);
alter table app_alpha.notes enable row level security;
alter table app_alpha.notes force row level security;
create policy notes_tenant on app_alpha.notes
  using (tenant_id = any ((select platform.my_tenants())::uuid[]));
grant usage on schema app_alpha to tenant_reader;
grant select on app_alpha.notes to tenant_reader;

alter table council.steps add column tenant_id uuid;
alter table council.steps add column app_slug text;
