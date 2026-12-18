drop function if exists studio.finish_job(uuid, timestamptz);
drop function if exists studio.heartbeat_job(uuid, int, timestamptz);
drop function if exists studio.claim_job(text, uuid, int, timestamptz);
drop table if exists studio.queue_names;
drop table if exists studio.last_claim;
drop table if exists studio.escalations;
drop table if exists studio.jobs;
