set lock_timeout = '5s';

create table studio.plan_nodes (
  id uuid primary key,
  parent_id uuid references studio.plan_nodes(id),
  level text not null check (level in ('mission', 'goal', 'milestone', 'task')),
  workspace text,
  title text not null,
  kind text,
  council text,
  owner_seat int,
  tags text[] not null default '{}',
  tenant_id uuid,
  app_slug text,
  state text not null default 'open',
  p50_min int,
  p90_min int,
  baseline_finish timestamptz,
  forecast_finish timestamptz,
  slack_min int,
  buffer_min int not null default 0,
  criticality real,
  blocked_by int not null default 0,
  done_check jsonb,
  rollup jsonb,
  started_at timestamptz,
  finished_at timestamptz,
  updated_at timestamptz not null default now()
);
create index plan_nodes_parent on studio.plan_nodes (parent_id);
create index plan_nodes_council_task on studio.plan_nodes (council, state) where level = 'task';

create table studio.plan_edges (
  from_id uuid not null references studio.plan_nodes(id),
  to_id uuid not null references studio.plan_nodes(id),
  kind text not null default 'needs' check (kind in ('needs', 'ripple')),
  lag_min int not null default 0,
  primary key (to_id, from_id)
);
create index plan_edges_from on studio.plan_edges (from_id);

create table studio.capacity (
  seat int primary key,
  lanes int not null,
  in_use int not null default 0
);

create table studio.task_estimates (
  kind text primary key,
  p50_min int not null,
  p90_min int not null,
  samples int not null default 0,
  source text not null check (source in ('seed', 'actuals'))
);

create table studio.task_actuals (
  id uuid primary key default gen_random_uuid(),
  kind text not null,
  minutes int not null
);

create table studio.plan_checks (
  id uuid primary key default gen_random_uuid(),
  node_id uuid not null references studio.plan_nodes(id),
  seat int,
  model text,
  kind text,
  passed boolean not null
);

create table studio.brief_lines (
  id uuid primary key default gen_random_uuid(),
  seat int not null,
  line text not null
);

create function studio.replan(node uuid) returns void
language plpgsql as $$
begin
  perform pg_advisory_xact_lock(hashtext('studio-replan'));
  update studio.plan_nodes
    set rollup = jsonb_build_object('open', state), updated_at = clock_timestamp()
    where id = node
       or id in (
         with recursive down as (
           select to_id from studio.plan_edges where from_id = node and kind = 'needs'
           union
           select e.to_id from studio.plan_edges e join down d on e.from_id = d.to_id where e.kind = 'needs'
         )
         select to_id from down
       );
end $$;

create function studio.add_actual(kind text, minutes int) returns text
language plpgsql as $$
declare
  n int;
  mid int;
  high int;
begin
  insert into studio.task_actuals (kind, minutes) values (kind, minutes);
  select count(*), percentile_cont(0.5) within group (order by task_actuals.minutes)::int,
         percentile_cont(0.9) within group (order by task_actuals.minutes)::int
    into n, mid, high
    from studio.task_actuals where studio.task_actuals.kind = add_actual.kind;
  if n >= 5 then
    update studio.task_estimates
      set samples = n, p50_min = mid, p90_min = high, source = 'actuals'
      where studio.task_estimates.kind = add_actual.kind;
  else
    update studio.task_estimates set samples = n where studio.task_estimates.kind = add_actual.kind;
  end if;
  return (select source from studio.task_estimates where studio.task_estimates.kind = add_actual.kind);
end $$;

create function studio.dispatch_ready() returns setof uuid
language plpgsql as $$
declare
  task record;
begin
  for task in
    select id, council from studio.plan_nodes
    where level = 'task' and blocked_by = 0 and state = 'open'
    order by criticality desc, slack_min asc, id
  loop
    insert into studio.jobs (id, queue, payload, visible_at, enqueued_at)
    values (task.id, task.council, '{}', clock_timestamp(), clock_timestamp())
    on conflict (id) do nothing;
    return next task.id;
  end loop;
end $$;

create function studio.slip(node uuid, minutes int) returns int
language plpgsql as $$
declare
  moved text;
  n int := 0;
  rec record;
begin
  select title into moved from studio.plan_nodes where id = node;
  for rec in
    with recursive down as (
      select to_id, 1 as depth from studio.plan_edges where from_id = node and kind = 'needs'
      union
      select e.to_id, d.depth + 1 from studio.plan_edges e
      join down d on e.from_id = d.to_id where e.kind = 'needs'
    )
    select p.owner_seat from down join studio.plan_nodes p on p.id = down.to_id
    union
    select p.owner_seat from studio.plan_edges e
    join studio.plan_nodes p on p.id = e.to_id
    where e.from_id = node and e.kind = 'ripple'
  loop
    insert into studio.brief_lines (seat, line)
    values (rec.owner_seat, moved || ' moved by ' || minutes || ' minutes');
    n := n + 1;
  end loop;
  return n;
end $$;

create function studio.handoff(task uuid) returns text
language sql stable as $$
  select left(string_agg(piece, ' '), 500)
  from (
    select title as piece from studio.plan_nodes where id = task
    union all
    select title from studio.plan_nodes where id = (select parent_id from studio.plan_nodes where id = task)
    union all
    select title from studio.plan_nodes
    where id in (select from_id from studio.plan_edges where to_id = task and kind = 'needs')
    limit 5
  ) parts
$$;

create function studio.pass_rate()
returns table(seat int, model text, kind text, rate numeric)
language sql stable as $$
  select seat, model, kind, avg(passed::int)::numeric
  from studio.plan_checks
  group by seat, model, kind
$$;
