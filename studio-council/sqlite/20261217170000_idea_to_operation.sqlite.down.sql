-- Undo 20261217170000_idea_to_operation.sqlite.sql on a copy first.
-- Does not drop items, decision_log, approvals, or the original step triggers.

DROP TRIGGER IF EXISTS organizational_memory_ai;
DROP TRIGGER IF EXISTS organizational_memory_ad;
DROP TRIGGER IF EXISTS organizational_memory_au;
DROP TABLE IF EXISTS organizational_memory_fts;
DROP TABLE IF EXISTS organizational_memory;

DROP TRIGGER IF EXISTS enforce_verified_by_inspector;

ALTER TABLE items DROP COLUMN verified_by;
ALTER TABLE items DROP COLUMN proof_vault_path;
ALTER TABLE items DROP COLUMN commit_sha;
ALTER TABLE items DROP COLUMN ripple_councils;
ALTER TABLE items DROP COLUMN quadrant;
ALTER TABLE items DROP COLUMN parent_ask_id;
ALTER TABLE items DROP COLUMN project_id;

ALTER TABLE decision_log DROP COLUMN irreversible;
ALTER TABLE decision_log DROP COLUMN owner_quote;
ALTER TABLE decision_log DROP COLUMN seats_against;
ALTER TABLE decision_log DROP COLUMN seats_for;

DROP TABLE IF EXISTS guards_audit;
DROP TABLE IF EXISTS three_way_matches;
DROP TABLE IF EXISTS part3_metrics;
DROP TABLE IF EXISTS council_votes;
DROP TABLE IF EXISTS ripple_edges;
DROP TABLE IF EXISTS wheel_seats;
DROP TABLE IF EXISTS projects;

DELETE FROM schema_migrations WHERE id = '20261217170000_idea_to_operation';
