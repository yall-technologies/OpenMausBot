CREATE TRIGGER IF NOT EXISTS owner_verdicts_kind
BEFORE INSERT ON owner_verdicts
WHEN NEW.target_kind NOT IN ('item', 'reply', 'report', 'audit')
BEGIN
  SELECT RAISE(ABORT, 'verdict target is not allowed');
END;
CREATE VIEW IF NOT EXISTS v_step_compliance AS
SELECT workspace,
       substr(started_at, 1, 10) AS day,
       signed_by AS role,
       SUM(CASE WHEN status = 'done' THEN 1.0 ELSE 0 END) / COUNT(*) AS ratio
FROM step_runs
GROUP BY workspace, substr(started_at, 1, 10), signed_by;
CREATE VIEW IF NOT EXISTS v_recall AS
SELECT SUM(CASE WHEN outcome = 'hit' THEN 1.0 ELSE 0 END)
         / NULLIF(SUM(CASE WHEN outcome IN ('hit', 'miss') THEN 1 ELSE 0 END), 0) AS hit_rate,
       SUM(CASE WHEN outcome = 'gap' THEN 1 ELSE 0 END) AS gaps
FROM recall_log;
CREATE VIEW IF NOT EXISTS v_owner_right AS
SELECT created_at, verdict,
       CASE WHEN verdict = 'right' THEN 1.0 WHEN verdict = 'partly' THEN 0.5 ELSE 0 END AS weight
FROM owner_verdicts
WHERE counted = 1 AND verdict IN ('right', 'partly', 'wrong');
INSERT OR IGNORE INTO owner_defaults (piece_id, question, choice, why, undoable, change_word, state)
VALUES
  ('kernels', 'what kernels means', 'leave it guessed', 'two readings differed and he did not pick one', 1, 'means', 'applied'),
  ('private-repo', 'whether studio-council moves to a private repo', 'private repo', 'the expert decision for step 0.3', 1, 'public', 'applied'),
  ('backend', 'the back-end approval', 'keep the current schema and add tables', 'his later line was that we can add to the one we have', 1, 'schema', 'applied'),
  ('builder-prompt', 'the updated builder prompt', 'the how is yours', 'his line was that the how is ours and the fixed part stays', 1, 'prompt', 'applied'),
  ('run-side', 'the nine run-side fixes on hold since 12:43 AM', 'stay on hold', 'he left them on hold and did not restart them', 1, 'run', 'applied'),
  ('report-time', 'the daily report time', '06:30 Mountain', 'the daily page is written by 06:30 Mountain', 1, 'time', 'applied'),
  ('first-user', 'who the first user is', 'himself', 'there are no outside users until he names them', 1, 'users', 'applied');
