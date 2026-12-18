UPDATE owner_terms SET means = 'Hormozi', meaning = 'Hormozi', state = 'confirmed' WHERE heard = 'Hermosi';
UPDATE owner_terms SET meaning = means, heard_as = heard, term = heard WHERE meaning IS NULL;
INSERT OR IGNORE INTO owner_terms (heard, means, state, term, heard_as, meaning) VALUES
  ('Hermosi / Layla Hermosi', 'Hormozi', 'confirmed', 'Hormozi', 'Hermosi / Layla Hermosi', 'Hormozi'),
  ('Layla Hermosi', 'Hormozi', 'confirmed', 'Hormozi', 'Layla Hermosi', 'Hormozi'),
  ('Mouse / Miles Bot / Mass bot', 'MausBot', 'confirmed', 'MausBot', 'Mouse / Miles Bot / Mass bot', 'MausBot'),
  ('Mouse', 'MausBot', 'confirmed', 'MausBot', 'Mouse', 'MausBot'),
  ('Miles Bot', 'MausBot', 'confirmed', 'MausBot', 'Miles Bot', 'MausBot'),
  ('Mass bot', 'MausBot', 'confirmed', 'MausBot', 'Mass bot', 'MausBot'),
  ('Force GPT', 'HorseGPT', 'confirmed', 'HorseGPT', 'Force GPT', 'HorseGPT'),
  ('Super base', 'Supabase', 'confirmed', 'Supabase', 'Super base', 'Supabase'),
  ('Colossal', 'Colossus', 'confirmed', 'Colossus', 'Colossal', 'Colossus'),
  ('6-inch butt', '6-inch putt', 'confirmed', '6-inch putt', '6-inch butt', '6-inch putt'),
  ('synchrony', 'sycophancy', 'confirmed', 'sycophancy', 'synchrony', 'sycophancy'),
  ('Eternal Command', 'Terminal command', 'confirmed', 'Terminal command', 'Eternal Command', 'Terminal command'),
  ('Jensen Howe', 'Jensen Huang', 'confirmed', 'Jensen Huang', 'Jensen Howe', 'Jensen Huang'),
  ('not scribe', 'Slack (a search for the word Slack)', 'confirmed', 'Slack', 'not scribe', 'Slack (a search for the word Slack)'),
  ('Grok stones', '', 'unknown', 'Grok stones', 'Grok stones', ''),
  ('pat it around', '', 'unknown', 'pat it around', 'pat it around', ''),
  ('kernels', '', 'guessed', 'kernels', 'kernels', '');
CREATE TABLE IF NOT EXISTS owner_defaults (
  piece_id TEXT PRIMARY KEY,
  question TEXT NOT NULL,
  choice TEXT NOT NULL,
  why TEXT NOT NULL,
  undoable INTEGER NOT NULL,
  change_word TEXT NOT NULL,
  state TEXT NOT NULL,
  ledger_id TEXT
);
CREATE TABLE IF NOT EXISTS owner_claims (
  piece_id TEXT NOT NULL,
  claim TEXT NOT NULL,
  checked_against TEXT NOT NULL,
  result TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS progress_marks (
  id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  body TEXT NOT NULL,
  marked_at TEXT NOT NULL
);
