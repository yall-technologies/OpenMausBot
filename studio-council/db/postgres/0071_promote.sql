create schema if not exists knowledge;

create table knowledge.learned_notes (
  id uuid primary key default gen_random_uuid(),
  body text not null,
  origin_id uuid not null
);

create table app_alpha.person_notes (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null,
  person_name text not null,
  body text not null
);

create table platform.reference_cards (
  id uuid primary key default gen_random_uuid(),
  body text not null
);

do $$ begin create role learner nologin; exception when duplicate_object then null; end $$;
grant usage on schema platform, knowledge to learner;
grant select on platform.reference_cards to learner;
grant select on knowledge.learned_notes to learner;

create function platform.promote(app_slug text, note_id uuid) returns uuid
language plpgsql as $$
declare
  targets text[];
  note_body text;
  learned uuid;
begin
  select adds_to into targets from platform.apps where slug = app_slug;
  if targets is null or not ('knowledge.learned_notes' = any (targets)) then
    raise exception 'app cannot promote';
  end if;
  select body into note_body from app_alpha.person_notes where id = note_id;
  if note_body is null then
    raise exception 'note is missing';
  end if;
  insert into knowledge.learned_notes (body, origin_id) values (note_body, note_id)
  returning id into learned;
  perform audit.append('owner', 'promote', app_slug, learned::text, jsonb_build_object('origin', note_id));
  return learned;
end $$;
