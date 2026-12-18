CREATE TABLE IF NOT EXISTS reuse_answers (
  task_id TEXT PRIMARY KEY,
  milestone TEXT NOT NULL,
  table_name TEXT NOT NULL,
  answer TEXT NOT NULL
);
