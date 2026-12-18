"""One job: prove the plan tree, recall filters, app walls, and correlation."""

from orchestrator.postgres_apply import apply

from tests.test_m1 import DB, _ok, _refused, _reset


def test_plan_rollup_dispatch_slip_and_estimates():
    _reset()
    apply(DB)
    _ok(
        "insert into studio.plan_nodes (id, level, title, council, owner_seat, state, criticality, slack_min, blocked_by) values"
        " ('10000000-0000-0000-0000-000000000010', 'mission', 'ship', 'build', 1, 'open', 1, 0, 0),"
        " ('10000000-0000-0000-0000-000000000011', 'goal', 'goal a', 'build', 2, 'open', 1, 0, 0),"
        " ('10000000-0000-0000-0000-000000000012', 'task', 'task a', 'build', 3, 'open', 9, 5, 0),"
        " ('10000000-0000-0000-0000-000000000013', 'task', 'task b', 'build', 4, 'open', 1, 1, 0),"
        " ('10000000-0000-0000-0000-000000000014', 'goal', 'goal b', 'council', 5, 'open', 1, 0, 0)"
    )
    _ok("update studio.plan_nodes set parent_id = '10000000-0000-0000-0000-000000000010' where id in ('10000000-0000-0000-0000-000000000011','10000000-0000-0000-0000-000000000014')")
    _ok("update studio.plan_nodes set parent_id = '10000000-0000-0000-0000-000000000011' where id in ('10000000-0000-0000-0000-000000000012','10000000-0000-0000-0000-000000000013')")
    _ok(
        "insert into studio.plan_edges (from_id, to_id, kind) values"
        " ('10000000-0000-0000-0000-000000000011', '10000000-0000-0000-0000-000000000012', 'needs'),"
        " ('10000000-0000-0000-0000-000000000011', '10000000-0000-0000-0000-000000000014', 'ripple')"
    )
    before = _ok("select updated_at from studio.plan_nodes where title = 'goal b'")
    _ok("select studio.replan('10000000-0000-0000-0000-000000000011')")
    assert _ok("select rollup->>'open' from studio.plan_nodes where title = 'task a'") == "open"
    assert _ok("select updated_at from studio.plan_nodes where title = 'goal b'") == before
    order = _ok("select studio.dispatch_ready()")
    assert order.splitlines()[0] == "10000000-0000-0000-0000-000000000012"
    assert _ok("select studio.slip('10000000-0000-0000-0000-000000000011', 15)") == "2"
    assert "moved by 15" in _ok("select line from studio.brief_lines order by seat limit 1")
    _ok("insert into studio.task_estimates (kind, p50_min, p90_min, source) values ('brief', 10, 20, 'seed')")
    for minutes in (4, 5, 6, 7, 8):
        _ok(f"select studio.add_actual('brief', {minutes})")
    assert _ok("select source from studio.task_estimates where kind = 'brief'") == "actuals"
    _ok("insert into studio.capacity (seat, lanes) values (3, 2)")
    assert _ok("select lanes from studio.capacity where seat = 3") == "2"
    note = _ok("select studio.handoff('10000000-0000-0000-0000-000000000012')")
    assert len(note) <= 500 and "task a" in note
    _ok(
        "insert into studio.plan_checks (node_id, seat, model, kind, passed) values"
        " ('10000000-0000-0000-0000-000000000012', 3, 'local', 'task', true)"
    )
    assert _ok("select rate::int from studio.pass_rate()") == "1"
    assert "plan_nodes_parent" in _ok("select indexname from pg_indexes where indexname = 'plan_nodes_parent'")
    assert "plan_nodes_council_task" in _ok("select indexdef from pg_indexes where indexname = 'plan_nodes_council_task'")
    assert "plan_edges_from" in _ok("select indexname from pg_indexes where indexname = 'plan_edges_from'")


def test_recall_filters_and_a_row_needs_an_owner_and_a_source():
    _reset()
    apply(DB)
    parent = "10000000-0000-0000-0000-000000000020"
    _refused("insert into memory.items (body) values ('no owner')")
    _ok(
        "insert into memory.items (body, owner, source, kind, parent_id) values"
        f" ('lesson about the gate', 'ceo', 'event-1', 'task', '{parent}')"
    )
    assert _ok(f"select memory.recall('gate', null, 'task', '{parent}')") == "lesson about the gate"
    assert _ok("select count(*) from memory.recall('gate', null, 'other', null)") == "0"
    assert "memory_items_open" in _ok("select indexdef from pg_indexes where indexname = 'memory_items_open'")


def test_provision_worker_with_app_and_correlation():
    _reset()
    apply(DB)
    _ok("select platform.provision_app('gamma')")
    assert _ok("select rolcanlogin from pg_roles where rolname = 'app_gamma_rt'") == "f"
    _refused("set role app_gamma_rt; select body from app_alpha.secret")
    _refused("set role tenant_reader; select platform_api.ping()")
    assert _ok("set role studio_worker; select studio_api.ready()") == "1"
    _refused("set role studio_worker; select id from studio.jobs")
    barn = _ok("insert into platform.tenants (kind, name) values ('barn', 'north') returning id")
    other = _ok("insert into platform.tenants (kind, name) values ('business', 'south') returning id")
    user = "11111111-1111-1111-1111-111111111111"
    _ok(f"insert into platform.tenant_members (tenant_id, user_id, role) values ('{barn}', '{user}', 'owner')")
    _ok(f"insert into platform.notes (tenant_id, body) values ('{barn}', 'ours'), ('{other}', 'theirs')")
    seen = _ok(f"set role tenant_reader; select platform.with_app('{user}')")
    assert "ours" in seen and "theirs" not in seen
    _ok("create table app_alpha.extra (id int)")
    assert "app_alpha.extra" in _ok("select platform.missing_classes()")
    _ok("insert into platform.data_classes (schema_name, table_name, class) values ('app_alpha', 'extra', 'private')")
    assert "app_alpha.extra" not in _ok("select coalesce(string_agg(name, ','), '') from platform.missing_classes() name")
    assert _ok(
        "select reloptions from pg_class c join pg_namespace n on n.oid = c.relnamespace"
        " where n.nspname = 'platform_api' and c.relname = 'people'"
    ).find("security_invoker=true") >= 0
    event = "22222222-2222-2222-2222-222222222222"
    corr = "33333333-3333-3333-3333-333333333333"
    _ok(f"select studio.append_event('{event}', 'owner', 4, 'note', 'ceo', '{{\"follow_up\":\"report\"}}', '{corr}', now())")
    assert _ok(f"select correlation_id from studio.events where id = '{event}'") == corr
    assert _ok(f"select correlation_id from studio.jobs where id = '{event}'") == corr
    _ok("insert into studio.packs (id, kind, engine_version) values ('software', 'department', '1')")
    for key in ("task_kinds", "done_checks", "role_cards", "questions", "ripple", "signals", "documents"):
        _ok(f"insert into studio.pack_rows (pack_id, table_name, row_key, body) values ('software', 'pack', '{key}', '{{\"{key}\":true}}')")
    assert _ok("select count(*) from studio.pack_rows where pack_id = 'software'") == "7"
    assert _ok("select count(*) from studio.read_pack('software', 'pack')") == "7"
    assert _ok("select is_nullable from information_schema.columns where table_schema = 'platform' and table_name = 'notes' and column_name = 'tenant_id'") == "NO"
    assert "notes_tenant" in _ok("select indexdef from pg_indexes where indexname = 'notes_tenant'")
