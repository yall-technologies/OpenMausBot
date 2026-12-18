CREATE TABLE IF NOT EXISTS checks_harness (
  id TEXT PRIMARY KEY,
  milestone TEXT NOT NULL REFERENCES milestones(id),
  kind TEXT NOT NULL CHECK (kind IN ('acceptance', 'objection', 'harness')),
  raised_by TEXT NOT NULL,
  claim TEXT NOT NULL,
  test_file TEXT,
  command TEXT NOT NULL,
  sha256 TEXT,
  seen_red_at TEXT,
  ever_failed_on_build INTEGER NOT NULL DEFAULT 0,
  last_result TEXT
);
INSERT OR IGNORE INTO checks_harness (
  id, milestone, kind, raised_by, claim, test_file, command, sha256, seen_red_at, ever_failed_on_build, last_result
)
SELECT id, milestone, kind, raised_by, claim, test_file, command, sha256, seen_red_at, ever_failed_on_build, last_result
FROM checks;
DROP TABLE checks;
ALTER TABLE checks_harness RENAME TO checks;
