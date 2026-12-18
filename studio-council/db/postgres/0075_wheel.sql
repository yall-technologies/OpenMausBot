create schema if not exists wheel;

create table wheel.inbound_events (
  id uuid primary key,
  source text not null,
  kind text not null,
  received_at timestamptz not null,
  payload jsonb not null,
  pulled_at timestamptz
);

alter table wheel.inbound_events enable row level security;
alter table wheel.inbound_events force row level security;

do $$ begin create role inbound_writer nologin; exception when duplicate_object then null; end $$;
grant usage on schema wheel to inbound_writer;
grant insert on wheel.inbound_events to inbound_writer;
create policy inbound_insert on wheel.inbound_events
  for insert to inbound_writer with check (true);
