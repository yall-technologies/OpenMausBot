-- PRD C2: sync_outbox becomes the local journal. Move any unsent outbox rows
-- into the journal as kind 'sync_row', then drop the outbox.
CREATE TABLE IF NOT EXISTS sync_outbox (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  table_name TEXT NOT NULL,
  row_id TEXT NOT NULL,
  row_version INTEGER NOT NULL,
  payload_json TEXT NOT NULL,
  sent INTEGER NOT NULL DEFAULT 0
);
INSERT INTO journal (id, stream, stream_seq, kind, payload, occurred_at)
SELECT 'outbox-' || seq, table_name,
       (SELECT COALESCE(MAX(stream_seq), 0) FROM journal j WHERE j.stream = o.table_name)
         + ROW_NUMBER() OVER (PARTITION BY table_name ORDER BY seq),
       'sync_row',
       json_object('row_id', row_id, 'row_version', row_version, 'payload_json', payload_json),
       datetime('now')
FROM sync_outbox o WHERE sent = 0;
DROP TABLE sync_outbox;
