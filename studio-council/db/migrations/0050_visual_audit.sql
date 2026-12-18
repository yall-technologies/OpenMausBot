CREATE TABLE IF NOT EXISTS visual_manifests (
  id TEXT PRIMARY KEY,
  commit_sha TEXT NOT NULL,
  pr_ref TEXT NOT NULL,
  manifest_hash TEXT NOT NULL,
  at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS a11y_proof (
  item_id TEXT NOT NULL,
  check_name TEXT NOT NULL,
  shot_path TEXT NOT NULL,
  PRIMARY KEY (item_id, check_name)
);
