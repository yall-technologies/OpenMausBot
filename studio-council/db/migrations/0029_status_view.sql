CREATE VIEW IF NOT EXISTS v_office_status AS
SELECT
  f.workspace AS workspace,
  f.critical_path AS milestone,
  f.p80_finish AS p80_finish,
  (
    SELECT output_path FROM gate_runs
    WHERE milestone = f.critical_path
    ORDER BY created_at DESC
    LIMIT 1
  ) AS last_proof
FROM forecasts f
WHERE f.rowid = (
  SELECT f2.rowid FROM forecasts f2
  WHERE f2.workspace = f.workspace
  ORDER BY f2.made_at DESC
  LIMIT 1
);
