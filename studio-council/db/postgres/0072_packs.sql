create table studio.packs (
  id text primary key,
  kind text not null check (kind in ('department', 'industry')),
  engine_version text not null,
  state text not null default 'draft'
);

create table studio.pack_rows (
  pack_id text not null references studio.packs(id),
  table_name text not null,
  row_key text not null,
  body jsonb not null,
  primary key (pack_id, table_name, row_key)
);

create table studio.engine_rows (
  table_name text not null,
  row_key text not null,
  body jsonb not null,
  primary key (table_name, row_key)
);

create function studio.read_pack(pack text, target text)
returns table(row_key text, body jsonb)
language sql stable as $$
  select e.row_key, coalesce(p.body, e.body)
  from studio.engine_rows e
  left join studio.pack_rows p
    on p.pack_id = pack and p.table_name = e.table_name and p.row_key = e.row_key
  where e.table_name = target
  union
  select p.row_key, p.body
  from studio.pack_rows p
  where p.pack_id = pack and p.table_name = target
    and not exists (
      select 1 from studio.engine_rows e
      where e.table_name = p.table_name and e.row_key = p.row_key
    )
$$;
