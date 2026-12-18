drop policy if exists inbound_insert on wheel.inbound_events;
revoke all on table wheel.inbound_events from inbound_writer;
revoke all on schema wheel from inbound_writer;
drop table if exists wheel.inbound_events;
drop schema if exists wheel cascade;
drop role if exists inbound_writer;
