CREATE TRIGGER IF NOT EXISTS memory_trust_ok
BEFORE INSERT ON organizational_memory
WHEN NEW.trust IS NOT NULL AND NEW.trust NOT IN ('proven', 'unproven', 'quarantined')
BEGIN
  SELECT RAISE(ABORT, 'bad trust');
END;

CREATE TRIGGER IF NOT EXISTS memory_no_delete
BEFORE DELETE ON organizational_memory
BEGIN
  SELECT RAISE(ABORT, 'memory rows are not deleted');
END;
