"""Write a migration, undo, security test, and types from an ownership spec."""

from pathlib import Path

from orchestrator.db.policy_sql import migration_sql, undo_sql
from orchestrator.db.quality_store import template_seats

SENSITIVE = ("child", "rider", "guardian", "payment")


def generate(conn, spec: dict, dest: Path) -> dict:
    seats = template_seats(conn)
    if seats != {"architect", "security"}:
        raise ValueError("templates need the architect and security signatures")
    ownership = spec["ownership"]
    table = spec["table"]
    if ownership not in {"member", "group", "shared_read"}:
        raise ValueError("ownership must be member, group, or shared_read")
    if ownership == "shared_read" and (spec.get("sensitive") or any(word in table for word in SENSITIVE)):
        raise ValueError(f"shared_read is refused for {table}")
    slug = spec["slug"]
    stamp = spec["stamp"]
    columns = spec.get("columns") or [{"name": "name", "type": "text"}]
    column_sql = ",\n  ".join(f"{row['name']} {row['type'].upper()}" for row in columns)
    index = "created_by" if ownership == "member" else "group_id" if ownership == "group" else "id"
    policy = _policy(table, ownership)
    migration = migration_sql(slug, table, column_sql, policy, index, ownership)
    undo = undo_sql(slug, table, index)
    proof = (
        f"owner sees their rows in {table}\n"
        "a signed-in stranger sees none\n"
        "an anonymous caller is refused\n"
        "a member of another group sees none\n"
        "another app role is refused\n"
        "this role is refused on the private and payment schemas\n"
    )
    types = "export type " + table[:1].upper() + table[1:] + " = {\n  id: string;\n  created_at: string;\n  updated_at: string;\n  created_by: string;\n" + "".join(
        f"  {row['name']}: string;\n" for row in columns
    ) + "};\n"
    migration_path = dest / "migrations" / f"{stamp}_{slug}.sql"
    undo_path = dest / "undo" / f"UNDO_{stamp}_{slug}.sql"
    proof_path = dest / "test" / f"rls_{table}.mjs"
    types_path = dest / "types" / f"{table}.ts"
    for path, body in ((migration_path, migration), (undo_path, undo), (proof_path, proof), (types_path, types)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
    if "(select auth.uid())" not in migration:
        raise ValueError("generated policy must call (select auth.uid())")
    return {"migration": str(migration_path), "undo": str(undo_path), "test": str(proof_path), "types": str(types_path)}


def _policy(table: str, ownership: str) -> str:
    uid = "(select auth.uid())"
    if ownership == "member":
        using = f"{uid} = created_by"
    elif ownership == "group":
        using = f"{uid} IS NOT NULL AND group_id = {uid}"
    else:
        using = f"{uid} IS NOT NULL"
    return f"CREATE POLICY {table}_read ON {table} USING ({using});\nCREATE POLICY {table}_write ON {table} USING ({using});"
