create schema if not exists council;

create table council.runs (
  id uuid primary key
);

create table council.steps (
  run_id uuid not null references council.runs(id),
  step_key text not null,
  status text not null check (status in ('pending', 'finished')),
  unique (run_id, step_key)
);

create function council.next_step(run uuid) returns text
language sql stable as $$
  select step_key from council.steps
  where run_id = run and status = 'pending'
  order by step_key
  limit 1
$$;
