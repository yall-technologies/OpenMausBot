grant usage on schema studio to authenticated, service_role;
revoke update, delete, truncate on studio.events from public, authenticated, service_role;

create function studio.refuse_event() returns trigger
language plpgsql as $$
begin
  raise exception 'studio.events cannot be edited';
end $$;

create trigger events_no_update before update on studio.events
for each row execute function studio.refuse_event();
create trigger events_no_delete before delete on studio.events
for each row execute function studio.refuse_event();
create trigger events_no_truncate before truncate on studio.events
for each statement execute function studio.refuse_event();

create view memory.memory_archive as
  select * from memory.items where valid_to is not null;

create function memory.short_enough() returns trigger
language plpgsql as $$
begin
  if array_length(regexp_split_to_array(trim(new.body), '\s+'), 1) > 120 then
    raise exception 'memory row is over 120 words';
  end if;
  return new;
end $$;

create trigger memory_short before insert or update of body on memory.items
for each row execute function memory.short_enough();
