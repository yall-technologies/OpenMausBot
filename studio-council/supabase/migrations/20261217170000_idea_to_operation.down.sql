-- Undo 20261217170000_idea_to_operation.sql on a database copy first.

DROP POLICY IF EXISTS wheel_seats_read ON wheel_seats;
DROP POLICY IF EXISTS ripple_edges_read ON ripple_edges;
REVOKE ALL ON wheel_seats, ripple_edges FROM authenticated;

DROP TABLE IF EXISTS guards_audit;
DROP TABLE IF EXISTS three_way_matches;
DROP TABLE IF EXISTS part3_metrics;
DROP TABLE IF EXISTS organizational_memory;
DROP TABLE IF EXISTS approvals;
DROP TABLE IF EXISTS decision_log;
DROP TABLE IF EXISTS council_votes;
DROP TRIGGER IF EXISTS enforce_item_circle ON items;
DROP FUNCTION IF EXISTS items_no_skip();
DROP TABLE IF EXISTS items;
DROP TABLE IF EXISTS ripple_edges;
DROP TABLE IF EXISTS wheel_seats;
DROP TABLE IF EXISTS projects;
DELETE FROM schema_migrations WHERE id = '20261217170000_idea_to_operation';
DROP TABLE IF EXISTS schema_migrations;
