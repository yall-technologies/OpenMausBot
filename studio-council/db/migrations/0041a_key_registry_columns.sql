-- Track 1 (0019d) and Track 3 (0042) both define key_registry. Track 1's came
-- first with three columns, so Track 3's CREATE is skipped on a merged database.
-- Add Track 3's columns here, nullable, so rows from either side fit.
ALTER TABLE key_registry ADD COLUMN capability_id TEXT;
ALTER TABLE key_registry ADD COLUMN vendor TEXT;
ALTER TABLE key_registry ADD COLUMN scope TEXT;
ALTER TABLE key_registry ADD COLUMN access TEXT CHECK (access IN ('read','write'));
ALTER TABLE key_registry ADD COLUMN used_by TEXT;
ALTER TABLE key_registry ADD COLUMN stored_in TEXT;
ALTER TABLE key_registry ADD COLUMN expires_at TEXT;
ALTER TABLE key_registry ADD COLUMN revoke_steps TEXT;
ALTER TABLE key_registry ADD COLUMN last_review_at TEXT;
