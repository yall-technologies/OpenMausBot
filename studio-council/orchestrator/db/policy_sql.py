"""SQL text the policy generator writes into a scratch migration."""


def migration_sql(slug: str, table: str, column_sql: str, policy: str, index: str, ownership: str) -> str:
    return f"""-- generated-by: studio-policy
CREATE SCHEMA IF NOT EXISTS app_{slug};
CREATE ROLE app_{slug}_rt;
INSERT INTO platform.apps (slug) VALUES ('{slug}');
CREATE TABLE app_{slug}.{table} (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  created_by TEXT NOT NULL,
  {column_sql}
);
ALTER TABLE app_{slug}.{table} ENABLE ROW LEVEL SECURITY;
{policy}
CREATE INDEX {table}_{index} ON app_{slug}.{table} ({index});
INSERT INTO platform.data_classes (table_name, class) VALUES ('{table}', '{ownership}');
"""


def undo_sql(slug: str, table: str, index: str) -> str:
    return f"""DROP INDEX IF EXISTS {table}_{index};
DROP TABLE IF EXISTS app_{slug}.{table};
DROP ROLE IF EXISTS app_{slug}_rt;
DROP SCHEMA IF EXISTS app_{slug};
DELETE FROM platform.apps WHERE slug = '{slug}';
"""
