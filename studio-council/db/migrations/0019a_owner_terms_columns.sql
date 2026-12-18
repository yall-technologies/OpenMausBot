-- 0019 shipped owner_terms with two columns. Track 1 later edited 0019 in place
-- to add these five; a database already past 0019 never got them. They live
-- here now so every database gets them once.
ALTER TABLE owner_terms ADD COLUMN state TEXT NOT NULL DEFAULT 'confirmed';
ALTER TABLE owner_terms ADD COLUMN term TEXT;
ALTER TABLE owner_terms ADD COLUMN heard_as TEXT;
ALTER TABLE owner_terms ADD COLUMN meaning TEXT;
ALTER TABLE owner_terms ADD COLUMN ledger_id TEXT;
