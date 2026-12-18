"""One job: prove the remaining local walls, the trace, and the small gates."""

import ast
import json
from pathlib import Path

import pytest

from orchestrator.blob_store import accept
from orchestrator.brief_pack import pack
from orchestrator.db.migrate import FORBIDDEN, migration_files
from orchestrator.db.trace_io import find
from orchestrator.deploy_guard import deploy
from orchestrator.help_reply import answer
from orchestrator.memory_review import recheck
from orchestrator.migration_lint import check_index, check_lock, check_split
from orchestrator.ownership import check
from orchestrator.postgres_apply import apply
from orchestrator.submission import build_from_doc, review
from tests.plants import connect
from tests.test_m1 import DB, _ok, _refused, _reset


def test_anon_cannot_read_the_wheel_and_the_bridge_matches():
    _reset()
    apply(DB)
    for table in ("wheel.projects", "wheel.wheel_seats", "wheel.ripple_edges"):
        _refused(f"set role anon; select * from {table}")
        assert _ok(
            "select relrowsecurity::text from pg_class c join pg_namespace n on n.oid = c.relnamespace"
            f" where n.nspname = '{table.split('.')[0]}' and c.relname = '{table.split('.')[1]}'"
        ) == "true"
    _ok("insert into platform.org_members values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', 'owner')")
    _ok("insert into platform.barn_members values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'cccccccc-cccc-cccc-cccc-cccccccccccc', 'member')")
    _ok("insert into platform.group_members values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'dddddddd-dddd-dddd-dddd-dddddddddddd', 'manager')")
    assert _ok("select count(*) from platform.member_bridge") == "3"
    assert _ok("select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'studio_api' and c.relkind = 'r'") == "0"
    assert _ok("select count(*) from pg_namespace where nspname = 'knowledge'") == "1"
    _ok("select platform.provision_app('delta')")
    assert _ok("select count(*) from pg_namespace where nspname = 'app_delta'") == "1"
    assert _ok("select count(*) from pg_auth_members m join pg_roles r on r.oid = m.roleid where r.rolname = 'migrator'") == "0"
    barn = _ok("insert into platform.tenants (kind, name) values ('barn', 'north') returning id")
    other = _ok("insert into platform.tenants (kind, name) values ('business', 'south') returning id")
    user = "11111111-1111-1111-1111-111111111111"
    _ok(f"insert into platform.tenant_members (tenant_id, user_id, role) values ('{barn}', '{user}', 'owner')")
    _ok(f"insert into app_alpha.notes (tenant_id, body) values ('{barn}', 'ours'), ('{other}', 'theirs')")
    seen = _ok(
        "set role tenant_reader; "
        f"select set_config('request.jwt.claim.sub', '{user}', true); "
        "select string_agg(body, ',' order by body) from app_alpha.notes"
    )
    assert seen.endswith("ours") and "theirs" not in seen
    assert _ok("select column_name from information_schema.columns where table_name = 'steps' and column_name = 'tenant_id'") == "tenant_id"
    _ok("insert into studio.packs (id, kind, engine_version) values ('software', 'department', '1'), ('equine', 'industry', '1')")
    for key in ("word_list", "trade_facts", "shared_tables", "season", "starter_modules", "ratios"):
        _ok(f"insert into studio.pack_rows (pack_id, table_name, row_key, body) values ('equine', 'pack', '{key}', '{{}}')")
    assert _ok("select count(*) from studio.pack_rows where pack_id = 'equine'") == "6"
    assert _ok("select id from studio.packs order by ctid") == "software\nequine"


def test_the_local_gates_and_the_trace(tmp_path: Path):
    huge = "word " * 20000
    assert len(pack(["kept", huge])) < 2400 * 4
    assert pack(["kept"]) == "kept"
    conn = connect(tmp_path)
    conn.execute(
        "INSERT INTO memory_reviews (id, body, owner, review_by) VALUES ('m1', 'old fact', 'ceo', '2026-12-01 00:00:00')"
    )
    assert recheck(conn, "2026-12-18 01:00:00") == 1
    assert conn.execute("SELECT rechecked_at FROM memory_reviews").fetchone()[0] == "2026-12-18 01:00:00"
    model = json.loads(Path("control/embed.json").read_text())["model"]
    assert model == "nomic-embed-text"
    assert json.loads(Path("control/stage1.json").read_text())["checks"] == ["heartbeat", "uptime probe"]
    with pytest.raises(ValueError):
        check("shared_read")
    check("tenant")
    assert accept("studio/abc", "abc") == "studio/abc"
    with pytest.raises(ValueError):
        accept("public/abc", "abc")
    with pytest.raises(RuntimeError):
        deploy()
    cited = answer({"id": "help-1", "body": "Open the gate."})
    assert cited["sources"][0]["id"] == "help-1"
    assert answer(None)["handoff"] is True
    with pytest.raises(RuntimeError):
        review("os.system('x')")
    assert build_from_doc(Path("docs/sample_app.md").read_text()) == "sample ok"
    with pytest.raises(ValueError):
        check_lock("lock table events in access exclusive mode")
    with pytest.raises(ValueError):
        check_index("create index on events (id);", True)
    check_index("create index concurrently on events (id);", True)
    with pytest.raises(ValueError):
        check_split("alter table t drop column a; alter table t add column b int;")
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / FORBIDDEN).write_text("not sql")
    (folder / "0001_ok.sql").write_text("select 1;")
    assert FORBIDDEN not in [path.name for path in migration_files(folder)]
    tree = ast.parse(Path("orchestrator/journal.py").read_text())
    modules = [node.module for node in tree.body if isinstance(node, ast.ImportFrom)]
    assert modules == ["orchestrator.db"]
    for kind, ref in (("model", "call-1"), ("queue", "job-1"), ("web", "req-1")):
        from orchestrator.db.trace_io import add
        add(conn, kind, "corr-1", kind, ref)
    found = {row[0] for row in find(conn, "corr-1")}
    assert found == {"web", "queue", "model"}
