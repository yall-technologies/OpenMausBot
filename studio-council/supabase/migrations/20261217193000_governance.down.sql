-- Undo 20261217193000_governance.sql on a database copy first.

DROP TABLE IF EXISTS turn_capture;
DROP TABLE IF EXISTS council_handoffs;
DROP TABLE IF EXISTS spend_ledger;
DELETE FROM schema_migrations WHERE id = '20261217193000_governance';
