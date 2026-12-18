drop trigger if exists memory_short on memory.items;
drop function if exists memory.short_enough();
drop view if exists memory.memory_archive;
drop trigger if exists events_no_truncate on studio.events;
drop trigger if exists events_no_delete on studio.events;
drop trigger if exists events_no_update on studio.events;
drop function if exists studio.refuse_event();
