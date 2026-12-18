drop function if exists platform.missing_classes();
drop function if exists platform.with_app(uuid);
drop function if exists platform.provision_app(text);
revoke all on schema studio_api from studio_worker;
drop function if exists studio_api.ready();
drop schema if exists studio_api cascade;
drop role if exists studio_worker;
drop function if exists platform_api.ping();
drop view if exists platform_api.people;
drop table if exists platform.people;
drop schema if exists platform_api cascade;
drop trigger if exists memory_owner_source on memory.items;
drop function if exists memory.require_owner_source();
drop function if exists memory.recall(text, uuid, text, uuid);
create function memory.recall(query text, tenant uuid default null) returns setof text
language sql stable as $$
  select body from memory.items
  where valid_to is null
    and (tenant is null or tenant_id = tenant)
    and position(lower(query) in lower(body)) > 0
  order by uses desc, id
  limit 5
$$;
drop index if exists memory_items_open;
alter table memory.items drop column if exists parent_id;
alter table memory.items drop column if exists kind;
alter table memory.items drop column if exists node_id;
alter table memory.items drop column if exists source;
