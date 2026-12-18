CREATE TABLE IF NOT EXISTS ui_signals (
  app_slug TEXT NOT NULL,
  screen TEXT NOT NULL,
  metric TEXT NOT NULL,
  period TEXT NOT NULL,
  value REAL NOT NULL,
  source TEXT NOT NULL,
  PRIMARY KEY (app_slug, screen, metric, period, source)
);

CREATE TABLE IF NOT EXISTS screen_levels (
  app_slug TEXT NOT NULL,
  screen TEXT NOT NULL,
  level REAL NOT NULL,
  PRIMARY KEY (app_slug, screen)
);

CREATE TABLE IF NOT EXISTS design_trials (
  id TEXT PRIMARY KEY,
  app_slug TEXT NOT NULL,
  screen TEXT NOT NULL,
  screen_type TEXT NOT NULL,
  change_name TEXT NOT NULL,
  before_score REAL NOT NULL,
  after_score REAL NOT NULL,
  shot_ref TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('kept', 'undone'))
);
