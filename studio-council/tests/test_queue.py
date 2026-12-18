"""One job: prove steps resume, the job window, the wheel insert role, and event immutability."""

from orchestrator.postgres_apply import apply, undo

from tests.test_m1 import DB, _ok, _refused, _reset


def test_a_finished_step_is_not_run_again_and_events_cannot_be_edited():
    _reset()
    apply(DB)
    _ok("insert into council.runs (id) values ('66666666-6666-6666-6666-666666666666')")
    _ok(
        "insert into council.steps (run_id, step_key, status) values"
        " ('66666666-6666-6666-6666-666666666666', '01', 'finished'),"
        " ('66666666-6666-6666-6666-666666666666', '02', 'pending')"
    )
    assert _ok("select council.next_step('66666666-6666-6666-6666-666666666666')") == "02"
    _refused(
        "insert into council.steps (run_id, step_key, status) values"
        " ('66666666-6666-6666-6666-666666666666', '01', 'pending')"
    )
    _ok(
        "insert into studio.events (id, stream, stream_seq, kind, actor, correlation_id, occurred_at)"
        " values ('12121212-1212-1212-1212-121212121212', 'owner', 1, 'note', 'ceo',"
        " '13131313-1313-1313-1313-131313131313', now())"
    )
    _refused("update studio.events set actor = 'x'")
    _refused("delete from studio.events")
    _refused("truncate studio.events")
    _refused("set role authenticated; update studio.events set actor = 'x'")
    _refused("set role authenticated; delete from studio.events")
    _refused("set role service_role; truncate studio.events")
    _refused("insert into platform.data_classes (schema_name, table_name, class) values ('app_alpha', 'secret', 'secret')")
    _refused("insert into memory.items (body) values ('" + " word" * 121 + "')")
    _ok("insert into memory.items (body, owner, source) values ('a short fact', 'ceo', 'owner')")
    _ok("update memory.items set valid_to = now() where body = 'a short fact'")
    assert _ok("select body from memory.memory_archive") == "a short fact"


def test_a_killed_worker_takes_the_job_again_and_a_failed_job_opens_an_escalation():
    _reset()
    apply(DB)
    worker = "77777777-7777-7777-7777-777777777777"
    _refused(f"select studio.claim_job('build', '{worker}', 300, '2026-12-18 12:00:00+00')")
    _ok(f"insert into studio.workers (user_id, last_seen) values ('{worker}', '2026-12-18 12:00:00+00')")
    tenant_a = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    tenant_b = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    _ok(
        "insert into studio.jobs (id, queue, tenant_id, visible_at, enqueued_at, attempts) values"
        f" ('10000000-0000-0000-0000-000000000001', 'build', '{tenant_a}', '2026-12-18 12:00:00+00', '2026-12-18 12:00:00+00', 3),"
        f" ('10000000-0000-0000-0000-000000000002', 'build', '{tenant_b}', '2026-12-18 12:00:00+00', '2026-12-18 12:00:01+00', 3)"
    )
    first = _ok(f"select studio.claim_job('build', '{worker}', 300, '2026-12-18 12:00:00+00')")
    second = _ok(f"select studio.claim_job('build', '{worker}', 300, '2026-12-18 12:00:00+00')")
    assert first == "10000000-0000-0000-0000-000000000001"
    assert second == "10000000-0000-0000-0000-000000000002"
    assert _ok(f"select studio.claim_job('build', '{worker}', 300, '2026-12-18 12:01:00+00')") == ""
    assert _ok(f"select studio.claim_job('build', '{worker}', 300, '2026-12-18 12:06:00+00')") == first
    _ok("select studio.heartbeat_job('10000000-0000-0000-0000-000000000002', 300, '2026-12-18 12:06:00+00')")
    assert _ok(f"select studio.claim_job('build', '{worker}', 300, '2026-12-18 12:10:00+00')") == ""
    _ok("select studio.finish_job('10000000-0000-0000-0000-000000000001', '2026-12-18 12:12:00+00')")
    _ok("select studio.finish_job('10000000-0000-0000-0000-000000000002', '2026-12-18 12:12:00+00')")
    _ok(
        "insert into studio.jobs (id, queue, tenant_id, visible_at, enqueued_at, attempts) values"
        f" ('10000000-0000-0000-0000-000000000003', 'build', '{tenant_a}', '2026-12-18 12:12:00+00', '2026-12-18 12:12:00+00', 1)"
    )
    assert _ok(f"select studio.claim_job('build', '{worker}', 300, '2026-12-18 12:12:00+00')") == "10000000-0000-0000-0000-000000000003"
    assert _ok(f"select studio.claim_job('build', '{worker}', 300, '2026-12-18 12:18:00+00')") == ""
    assert _ok("select count(*) from studio.jobs where archived_at is not null") == "2"
    assert _ok("select count(*) from studio.escalations") == "1"
    assert _ok("select queue from studio.jobs where id = '10000000-0000-0000-0000-000000000003'") == "build_dead"
    assert _ok("select count(*) from studio.queue_names") == "12"


def test_the_insert_role_cannot_read_the_wheel_and_one_append_writes_the_job():
    _reset()
    apply(DB)
    _ok(
        "set role inbound_writer; insert into wheel.inbound_events (id, source, kind, received_at, payload)"
        " values ('88888888-8888-8888-8888-888888888888', 'support', 'note', now(), '{}')"
    )
    _refused("set role inbound_writer; select source from wheel.inbound_events")
    event = "99999999-9999-9999-9999-999999999999"
    corr = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    _ok(
        "select studio.append_event("
        f"'{event}', 'owner', 1, 'note', 'ceo', '{{\"follow_up\":\"night\"}}', '{corr}', now())"
    )
    assert _ok("select count(*) from studio.events where id = '" + event + "'") == "1"
    assert _ok("select count(*) from studio.event_state where id = '" + event + "'") == "1"
    assert _ok("select queue from studio.jobs where id = '" + event + "'") == "night"
    other = "abababab-abab-abab-abab-abababababab"
    _refused("select studio.append_event("
             f"'{other}', 'owner', 9, 'missing', 'ceo', '{{}}', '{corr}', now())")
    assert _ok("select count(*) from studio.events where id = '" + other + "'") == "0"
    undo(DB)
    apply(DB)
    assert _ok("select count(*) from studio.queue_names") == "12"
