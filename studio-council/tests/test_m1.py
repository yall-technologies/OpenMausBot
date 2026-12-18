"""One job: prove the local Postgres back end — undo, walls, chain, recall, once-only writes."""

import subprocess

from orchestrator.postgres_apply import apply, psql, undo

DB = "studio_m1"
FINGERPRINT = """
select n.nspname || '.' || c.relname || '.' || a.attname || ' ' || t.typname
from pg_attribute a
join pg_class c on c.oid = a.attrelid
join pg_namespace n on n.oid = c.relnamespace
join pg_type t on t.oid = a.atttypid
where n.nspname in ('platform', 'audit', 'studio', 'memory')
  and c.relkind = 'r' and a.attnum > 0 and not a.attisdropped
order by 1
"""


def _reset() -> None:
    subprocess.run(["sudo", "-u", "postgres", "dropdb", "--if-exists", DB], check=True)
    subprocess.run(["sudo", "-u", "postgres", "createdb", DB], check=True)


def _sql(statement: str) -> subprocess.CompletedProcess[str]:
    return psql(DB, ["-q", "-tA", "-c", statement])


def _ok(statement: str) -> str:
    done = _sql(statement)
    if done.returncode != 0:
        raise AssertionError(done.stderr or done.stdout)
    return done.stdout.strip()


def _refused(statement: str) -> None:
    done = _sql(statement)
    if done.returncode == 0:
        raise AssertionError(done.stdout)


def test_undo_and_reapply_leave_the_same_schema():
    _reset()
    apply(DB)
    first = _ok(FINGERPRINT)
    undo(DB)
    apply(DB)
    assert _ok(FINGERPRINT) == first
    assert "platform.tenants.kind text" in first
    assert "audit.ledger.body jsonb" in first
    assert "studio.effects.key text" in first


def test_app_role_cannot_read_another_app_or_the_private_schemas():
    _reset()
    apply(DB)
    _ok("insert into app_alpha.secret values (1, 'alpha')")
    assert _ok("set role app_alpha_rt; select body from app_alpha.secret") == "alpha"
    _refused("set role app_alpha_rt; select body from app_beta.secret")
    _refused("set role app_alpha_rt; select body from lockbox.secret")
    _refused("set role app_alpha_rt; select body from yalls_id.secret")


def test_a_tenant_cannot_read_another_tenants_rows():
    _reset()
    apply(DB)
    barn = _ok("insert into platform.tenants (kind, name) values ('barn', 'north') returning id")
    other = _ok("insert into platform.tenants (kind, name) values ('business', 'south') returning id")
    user = "11111111-1111-1111-1111-111111111111"
    _ok(f"insert into platform.tenant_members (tenant_id, user_id, role) values ('{barn}', '{user}', 'owner')")
    _ok(f"insert into platform.notes (tenant_id, body) values ('{barn}', 'ours'), ('{other}', 'theirs')")
    seen = _ok(
        "set role tenant_reader; "
        f"select set_config('request.jwt.claim.sub', '{user}', true); "
        "select string_agg(body, ',' order by body) from platform.notes"
    )
    assert seen.endswith("ours")
    assert "theirs" not in seen


def test_chain_verifies_until_a_row_is_tampered():
    _reset()
    apply(DB)
    _ok("select audit.append('owner', 'decision', 'ceo', 'ship', '{\"ok\":true}')")
    _ok("select audit.append('owner', 'decision', 'ceo', 'hold', '{\"ok\":false}')")
    assert _ok("select audit.verify('owner')") == "t"
    _ok("set session_replication_role = replica; update audit.ledger set body = '{\"ok\":1}' where subject = 'hold'")
    _ok("set session_replication_role = default")
    assert _ok("select audit.verify('owner')") == "f"
    _refused("update audit.ledger set kind = 'x'")
    _refused("delete from audit.ledger")
    _refused("truncate audit.ledger")


def test_recall_returns_the_planted_answer():
    _reset()
    apply(DB)
    _ok("insert into memory.recall_golden (question, answer) values ('gate', 'the gate ships on Friday')")
    _ok("insert into memory.items (body, owner, source) values ('the gate ships on Friday', 'ceo', 'owner')")
    assert _ok("select memory.recall('gate')") == "the gate ships on Friday"
    _ok("update memory.items set valid_to = now()")
    assert _ok("select count(*) from memory.recall('gate')") == "0"


def test_recall_keeps_five_and_hides_another_tenant():
    _reset()
    apply(DB)
    owner = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    stranger = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    for n in range(6):
        _ok(f"insert into memory.items (body, tenant_id, uses, owner, source) values ('barn fact {n}', '{owner}', {n}, 'ceo', 'owner')")
    _ok(f"insert into memory.items (body, tenant_id, owner, source) values ('secret barn fact', '{owner}', 'ceo', 'owner')")
    assert len(_ok(f"select memory.recall('barn', '{owner}')").splitlines()) == 5
    assert _ok(f"select count(*) from memory.recall('barn', '{stranger}')") == "0"


def test_ledger_edits_are_refused_for_every_role():
    _reset()
    apply(DB)
    _ok("select audit.append('owner', 'decision', 'ceo', 'ship', '{\"ok\":true}')")
    for role in ("authenticated", "service_role", "tenant_reader"):
        _refused(f"set role {role}; update audit.ledger set kind = 'x'")
        _refused(f"set role {role}; delete from audit.ledger")


def test_learner_cannot_read_private_and_promote_strips_person_fields():
    _reset()
    apply(DB)
    _ok("insert into platform.reference_cards (body) values ('public card')")
    assert _ok("set role learner; select body from platform.reference_cards") == "public card"
    _refused("set role learner; select body from app_alpha.person_notes")
    note = _ok(
        "insert into app_alpha.person_notes (tenant_id, person_name, body)"
        " values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Ada', 'a barn fact') returning id"
    )
    _ok("insert into platform.apps (slug, schema_name, runtime_role, state, adds_to)"
        " values ('alpha', 'app_alpha', 'app_alpha_rt', 'live', '{knowledge.learned_notes}')")
    learned = _ok(f"select platform.promote('alpha', '{note}')")
    columns = _ok(
        "select string_agg(column_name, ',' order by column_name) from information_schema.columns"
        " where table_schema = 'knowledge' and table_name = 'learned_notes'"
    )
    assert columns == "body,id,origin_id"
    assert _ok(f"select body from knowledge.learned_notes where id = '{learned}'") == "a barn fact"
    assert _ok("select count(*) from audit.ledger where kind = 'promote'") == "1"
    _refused("select platform.promote('missing', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa')")


def test_a_second_pack_sees_an_engine_fix_without_changing_the_engine():
    _reset()
    apply(DB)
    _ok("insert into studio.engine_rows (table_name, row_key, body) values ('checks', 'fixture', '{\"state\":\"verified\",\"text\":\"v1\"}')")
    _ok("insert into studio.packs (id, kind, engine_version) values ('software', 'department', '1'), ('agriculture', 'industry', '1')")
    before = _ok("select body::text from studio.engine_rows where row_key = 'fixture'")
    _ok("insert into studio.pack_rows (pack_id, table_name, row_key, body) values ('agriculture', 'checks', 'season', '{\"lead\":30}')")
    assert _ok("select body::text from studio.engine_rows where row_key = 'fixture'") == before
    _ok("update studio.engine_rows set body = '{\"state\":\"verified\",\"text\":\"v2\"}' where row_key = 'fixture'")
    assert _ok("select body->>'text' from studio.read_pack('software', 'checks') where row_key = 'fixture'") == "v2"
    assert _ok("select body->>'text' from studio.read_pack('agriculture', 'checks') where row_key = 'fixture'") == "v2"


def test_tenants_reject_a_bad_kind_and_the_member_index_exists():
    _reset()
    apply(DB)
    _refused("insert into platform.tenants (kind, name) values ('herd', 'nope')")
    _refused(
        "insert into platform.tenants (kind, name) values ('person', 'one');"
        "insert into platform.tenant_members (tenant_id, user_id, role)"
        " select id, 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'guest' from platform.tenants"
    )
    assert "tenant_members" in _ok("select indexdef from pg_indexes where indexname = 'tenant_members_user'")


def test_the_same_event_and_effect_happen_once():
    _reset()
    apply(DB)
    event = "22222222-2222-2222-2222-222222222222"
    corr = "33333333-3333-3333-3333-333333333333"
    call = (
        f"select studio.append_event('{event}', 'owner', 1, 'note', 'ceo', '{{}}', '{corr}', now())"
    )
    _ok(call)
    _ok(call)
    assert _ok("select count(*) from studio.events") == "1"
    assert _ok("select count(*) from studio.event_state") == "1"
    other = "55555555-5555-5555-5555-555555555555"
    _refused(
        f"select studio.append_event('{other}', 'owner', 1, 'note', 'ceo', '{{}}', '{corr}', now())"
    )
    assert _ok("select studio.effect_once('deploy', 'pull', '{}', '{\"link\":\"merge-1\"}')") == '{"link": "merge-1"}'
    assert _ok("select studio.effect_once('deploy', 'pull', '{}', '{\"link\":\"merge-2\"}')") == '{"link": "merge-1"}'
    assert _ok("select n from studio.effect_acts where key = 'deploy'") == "1"
    worker = "44444444-4444-4444-4444-444444444444"
    seen = _ok(f"select studio.claim_worker('{worker}')")
    assert _ok(f"select last_seen from studio.workers where user_id = '{worker}'") == seen
