CREATE TABLE IF NOT EXISTS capabilities (
  name TEXT PRIMARY KEY,
  status TEXT NOT NULL CHECK (status IN ('wanted', 'researching', 'ready')),
  how TEXT NOT NULL DEFAULT '',
  needs_json TEXT NOT NULL DEFAULT '[]',
  setup_steps TEXT NOT NULL DEFAULT '[]',
  granted_at TEXT,
  test_cmd TEXT NOT NULL DEFAULT '',
  last_test TEXT,
  last_result TEXT
);

CREATE TABLE IF NOT EXISTS key_registry (
  id TEXT PRIMARY KEY,
  capability TEXT NOT NULL,
  label TEXT NOT NULL,
  expires_on TEXT,
  secret_stored_as TEXT NOT NULL DEFAULT 'vault-ref'
);

CREATE TABLE IF NOT EXISTS setup_cards (
  capability TEXT PRIMARY KEY,
  position INTEGER NOT NULL,
  title TEXT NOT NULL,
  steps_json TEXT NOT NULL,
  minutes INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS broken_items (
  id TEXT PRIMARY KEY,
  capability TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity = 'Broken'),
  created_at TEXT NOT NULL
);

INSERT INTO setup_cards (capability, position, title, steps_json, minutes) VALUES
  ('text-the-owner', 1, 'Text the Owner', '[]', 5),
  ('github-pr', 2, 'GitHub pull-request rights on one repo', '[]', 5),
  ('posthog-read', 3, 'PostHog read key', '[]', 5),
  ('uptime', 4, 'Uptime monitor', '[]', 5),
  ('error-tracker', 5, 'Error tracker', '[]', 5),
  ('email-dns', 6, 'Email DNS records', '[]', 5),
  ('support-inbox', 7, 'Support inbox', '[]', 5),
  ('vault', 8, 'Vault and one service account', '[]', 5),
  ('payments', 9, 'Payment account and restricted key', '[]', 5),
  ('accounting', 10, 'Accounting invite', '[]', 5)
ON CONFLICT(capability) DO NOTHING;

INSERT INTO capabilities (name, status, test_cmd) VALUES
  ('text-the-owner', 'wanted', 'python3 -c "print(1)"'),
  ('github-pr', 'wanted', 'python3 -c "print(1)"'),
  ('posthog-read', 'wanted', 'python3 -c "print(1)"'),
  ('uptime', 'wanted', 'python3 -c "print(1)"'),
  ('error-tracker', 'wanted', 'python3 -c "print(1)"'),
  ('email-dns', 'wanted', 'python3 -c "print(1)"'),
  ('support-inbox', 'wanted', 'python3 -c "print(1)"'),
  ('vault', 'wanted', 'python3 -c "print(1)"'),
  ('payments', 'wanted', 'python3 -c "print(1)"'),
  ('accounting', 'wanted', 'python3 -c "print(1)"')
ON CONFLICT(name) DO NOTHING;
