set lock_timeout = '5s';

alter table studio.jobs add column correlation_id uuid;

create or replace function studio.append_event(
  event_id uuid, stream text, stream_seq int, kind text, actor text, payload jsonb, correlation_id uuid, occurred_at timestamptz
) returns void language plpgsql as $$
begin
  insert into studio.events (id, stream, stream_seq, kind, actor, payload, correlation_id, occurred_at)
  values (event_id, stream, stream_seq, kind, actor, payload, correlation_id, occurred_at)
  on conflict (id) do nothing;
  if found then
    insert into studio.event_state (id, kind) values (event_id, kind);
    if payload ? 'follow_up' then
      insert into studio.jobs (id, queue, payload, visible_at, enqueued_at, correlation_id)
      values (event_id, payload->>'follow_up', payload, occurred_at, occurred_at, correlation_id);
    end if;
  end if;
end $$;
