create table studio.jobs (
  id uuid primary key,
  queue text not null,
  tenant_id uuid,
  payload jsonb not null default '{}',
  read_ct int not null default 0,
  visible_at timestamptz not null,
  enqueued_at timestamptz not null,
  archived_at timestamptz,
  attempts int not null default 2
);

create table studio.escalations (
  id uuid primary key default gen_random_uuid(),
  job_id uuid not null,
  opened_at timestamptz not null
);

create table studio.last_claim (
  queue text primary key,
  tenant_id uuid
);

create table studio.queue_names (
  name text primary key
);
insert into studio.queue_names (name) values
  ('build'), ('council'), ('embed'), ('inbound'), ('night'), ('report'),
  ('build_dead'), ('council_dead'), ('embed_dead'), ('inbound_dead'), ('night_dead'), ('report_dead');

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
      insert into studio.jobs (id, queue, payload, visible_at, enqueued_at)
      values (event_id, payload->>'follow_up', payload, occurred_at, occurred_at);
    end if;
  end if;
end $$;

create function studio.claim_job(qname text, worker uuid, seconds int, as_of timestamptz)
returns uuid language plpgsql as $$
declare
  chosen uuid;
  last_tenant uuid;
  reads int;
  cap int;
begin
  if not exists (select 1 from studio.workers where user_id = worker) then
    raise exception 'worker is not signed in';
  end if;
  perform studio.claim_worker(worker);
  select tenant_id into last_tenant from studio.last_claim where studio.last_claim.queue = qname;
  select id, read_ct, attempts into chosen, reads, cap
  from studio.jobs
  where studio.jobs.queue = qname and archived_at is null and visible_at <= as_of
    and tenant_id is distinct from last_tenant
  order by enqueued_at, id
  limit 1;
  if chosen is null then
    select id, read_ct, attempts into chosen, reads, cap
    from studio.jobs
    where studio.jobs.queue = qname and archived_at is null and visible_at <= as_of
    order by enqueued_at, id
    limit 1;
  end if;
  if chosen is null then
    return null;
  end if;
  if reads + 1 > cap then
    update studio.jobs set queue = studio.jobs.queue || '_dead', read_ct = read_ct + 1 where id = chosen;
    insert into studio.escalations (job_id, opened_at) values (chosen, as_of);
    return null;
  end if;
  update studio.jobs
    set read_ct = read_ct + 1, visible_at = as_of + make_interval(secs => seconds)
    where id = chosen;
  insert into studio.last_claim (queue, tenant_id)
    values (qname, (select tenant_id from studio.jobs where id = chosen))
    on conflict (queue) do update set tenant_id = excluded.tenant_id;
  return chosen;
end $$;

create function studio.heartbeat_job(job uuid, seconds int, as_of timestamptz)
returns void language sql as $$
  update studio.jobs set visible_at = as_of + make_interval(secs => seconds) where id = job
$$;

create function studio.finish_job(job uuid, as_of timestamptz)
returns void language sql as $$
  update studio.jobs set archived_at = as_of where id = job
$$;
