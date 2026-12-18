"""Fixture quality gate, dependency check, registry, host map, and policy generator."""

import json
import os
import subprocess
import sys

from orchestrator.app_gate import locked_edit
from orchestrator.quality_baseline import write_baseline
from orchestrator.quality_gate import run_quality
from orchestrator.studio import ROOT
from tests.test_inbox_live import NOW, boot, call


def _clean(root):
    ui = root / "components" / "ui"
    ui.mkdir(parents=True)
    (ui / "button.tsx").write_text("export function Button() { return null }\n")
    page = root / "app" / "(app)" / "barn"
    page.mkdir(parents=True)
    (page / "page.tsx").write_text("const view = Button\n")
    (root / "lib" / "ai.ts").parent.mkdir(parents=True)
    (root / "lib" / "ai.ts").write_text("export function complete() { return 'ok' }\n")
    (page / "page.tsx").write_text("const view = Button\nconst model = complete\n")
    (root / "globals.css").write_text("color: #112233;\n")


def _lines(count: int) -> str:
    return "\n".join(f"const n{index} = {index}" for index in range(count)) + "\n"


def test_quality_rules_on_a_scratch_tree(tmp_path):
    clean = tmp_path / "clean"
    _clean(clean)
    ok = run_quality(clean, None)
    assert ok["errors"] == []
    assert set(ok["counts"]) == {"21", "22", "23", "25", "35", "41"}
    wide = tmp_path / "wide"
    _clean(wide)
    (wide / "wide.tsx").write_text(_lines(251))
    warned = run_quality(wide, None)
    assert warned["errors"] == [] and any("max-lines-warn" in line for line in warned["warnings"])
    long = tmp_path / "long"
    _clean(long)
    (long / "long.tsx").write_text(_lines(301))
    assert any("max-lines" in line and "warn" not in line for line in run_quality(long, None)["errors"])
    multi = tmp_path / "multi"
    _clean(multi)
    (multi / "pair.tsx").write_text("export function One() { return null }\nexport function Two() { return null }\n")
    assert any("multi-comp" in line for line in run_quality(multi, None)["errors"])
    raw = tmp_path / "raw"
    _clean(raw)
    (raw / "feature.tsx").write_text("const page = true\n<button>Save</button>\n")
    raw_result = run_quality(raw, None)
    assert any("feature.tsx: raw-control" in line for line in raw_result["errors"])
    assert not any("components/ui/button.tsx: raw-control" in line for line in raw_result["errors"])
    words = " ".join(f"token{index}" for index in range(60))
    cloned = tmp_path / "clone"
    _clean(cloned)
    (cloned / "a.ts").write_text(words + "\n")
    (cloned / "b.ts").write_text(words + "\n")
    assert any("clone" in line for line in run_quality(cloned, ["b.ts"])["errors"])
    short = " ".join(f"short{index}" for index in range(50))
    half = tmp_path / "half"
    _clean(half)
    (half / "a.ts").write_text(short + "\n")
    (half / "b.ts").write_text(short + "\n")
    assert any("clone" in line for line in run_quality(half, ["b.ts"])["errors"])
    slop = tmp_path / "slop"
    _clean(slop)
    (slop / "note.ts").write_text("const pending = 'TODO later'\n")
    assert run_quality(slop, [])["errors"] == []
    assert any("slop" in line for line in run_quality(slop, ["note.ts"])["errors"])
    colour = tmp_path / "colour"
    _clean(colour)
    (colour / "feature.tsx").write_text("export const ink = '#abcdef'\n")
    assert any("off-token" in line for line in run_quality(colour, None)["errors"])
    assert not any("globals.css" in line for line in run_quality(colour, None)["errors"])
    ai = tmp_path / "ai"
    _clean(ai)
    (ai / "feature.ts").write_text("import x from 'openai'\n")
    assert any("ai-outside" in line for line in run_quality(ai, None)["errors"])
    assert not any("lib/ai.ts: ai-outside" in line for line in run_quality(ai, None)["errors"])
    unused = tmp_path / "unused"
    _clean(unused)
    (unused / "orphan.ts").write_text("export const orphan = 1\n")
    assert any("unused-export" in line for line in run_quality(unused, ["orphan.ts"])["errors"])
    deep = tmp_path / "deep"
    _clean(deep)
    (deep / "fn.ts").write_text(
        "function fat(a, b, c, d, e) {\n" + "\n".join(f"  const v{index} = {index}" for index in range(51)) + "\n"
        + "  if (1) { if (1) { if (1) { if (1) { const nested = 1 } } } }\n"
        + "\n".join("  if (1) { const hit = 1 }" for _ in range(11))
        + "\n}\n"
    )
    names = " ".join(run_quality(deep, None)["errors"])
    assert "function-lines" in names and "function-params" in names and "function-depth" in names and "function-complexity" in names
    listed = tmp_path / "listed"
    _clean(listed)
    (listed / "items.ts").write_text("const rows = [{id: 1}, {id: 2}, {id: 3}]\n")
    assert run_quality(listed, None)["counts"]["23"] == 1
    (listed / "migrations").mkdir()
    (listed / "migrations" / "one.sql").write_text("CREATE TABLE hay (id TEXT);\n")
    assert run_quality(listed, None)["counts"]["35"] == 1
    (listed / "migrations" / "hand.sql").write_text("CREATE POLICY hay_read ON hay USING (true);\n")
    assert any("hand-policy" in line for line in run_quality(listed, None)["errors"])
    (listed / "journeys.json").write_text(json.dumps([{"name": "find-hay"}]))
    assert run_quality(listed, None)["counts"]["41"] == 1
    many = tmp_path / "many"
    many.mkdir()
    for index in range(50):
        (many / f"file{index}.ts").write_text(_lines(301))
    written = json.loads(write_baseline(many).read_text())
    assert sum(1 for row in written["violations"] if row["rule"] == "max-lines") == 50


def test_baseline_night_and_splits(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        app = tmp_path / "app"
        _clean(app)
        (app / "old.tsx").write_text(_lines(310))
        call(base, "POST", "/api/quality/baseline", {"root": str(app), "mode": "write"})
        (app / "old.tsx").write_text(_lines(320))
        worse = call(base, "POST", "/api/quality/baseline", {"root": str(app), "mode": "check", "accepted": {}})[1]
        assert worse["ok"] is False and any("worse" in item or "grew" in item for item in worse["problems"])
        fresh = tmp_path / "fresh"
        _clean(fresh)
        call(base, "POST", "/api/quality/baseline", {"root": str(fresh), "mode": "write"})
        (fresh / "new.tsx").write_text("<button>Save</button>\n")
        added = call(base, "POST", "/api/quality/baseline", {"root": str(fresh), "mode": "check"})[1]
        assert added["ok"] is False and any("not in baseline" in item for item in added["problems"])
        grown = tmp_path / "grown"
        _clean(grown)
        (grown / "one.tsx").write_text(_lines(301))
        call(base, "POST", "/api/quality/baseline", {"root": str(grown), "mode": "write"})
        grew = call(base, "POST", "/api/quality/baseline", {"root": str(grown), "mode": "check", "accepted": {}})[1]
        assert any("baseline grew" in item for item in grew["problems"])
        shrink = tmp_path / "shrink"
        _clean(shrink)
        (shrink / "one.tsx").write_text(_lines(301))
        call(base, "POST", "/api/quality/baseline", {"root": str(shrink), "mode": "write"})
        (shrink / "one.tsx").write_text("const small = 1\n")
        fixed = call(base, "POST", "/api/quality/baseline", {"root": str(shrink), "mode": "check"})[1]
        assert fixed["ok"] is True and fixed["rewritten"] is True
        recorded = json.loads((shrink / ".studio-quality-baseline.json").read_text())["violations"]
        assert not any(row["file"] == "one.tsx" and row["rule"] == "max-lines" for row in recorded)
        splits = tmp_path / "splits"
        _clean(splits)
        for name, count in (("a.tsx", 330), ("b.tsx", 320), ("c.tsx", 310)):
            (splits / name).write_text(_lines(count))
        write_baseline(splits)
        named = call(base, "POST", "/api/quality/splits", {"root": str(splits), "now": NOW})[1]["files"]
        assert named == ["a.tsx", "b.tsx", "c.tsx"]
        texts = [row["text"] for row in studio.inbox.items()]
        assert texts == ["split a.tsx", "split b.tsx", "split c.tsx"]
        first = call(base, "POST", "/api/quality/night", {"root": str(app), "night": "2026-12-17"})[1]
        assert first["last_night"] is None and "21" in first["tonight"]
        second = call(base, "POST", "/api/quality/night", {"root": str(app), "night": "2026-12-18"})[1]
        assert second["last_night"] == first["tonight"]
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT)
        cli = subprocess.run(
            [sys.executable, "-m", "orchestrator.cli", "--db", str(studio.db_path), "--horse", str(studio.horse),
             "--worktrees", str(studio.worktrees), "--context", str(studio.context_root), "quality", "--app", str(clean_ok(tmp_path))],
            cwd=ROOT, env=env, capture_output=True, text=True,
        )
        assert cli.returncode == 0 and "21" in cli.stdout
        bad = tmp_path / "badcli"
        _clean(bad)
        (bad / "long.tsx").write_text(_lines(301))
        failed = subprocess.run(
            [sys.executable, "-m", "orchestrator.cli", "--db", str(studio.db_path), "--horse", str(studio.horse),
             "--worktrees", str(studio.worktrees), "--context", str(studio.context_root), "quality", "--app", str(bad)],
            cwd=ROOT, env=env, capture_output=True, text=True,
        )
        assert failed.returncode == 1
    finally:
        httpd.shutdown()


def clean_ok(tmp_path):
    root = tmp_path / "cli-clean"
    _clean(root)
    return root


def test_missing_package_table_and_env_fail_the_commit(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        lock = tmp_path / "package.json"
        lock.write_text(json.dumps({"dependencies": {"react": "1.0.0"}}))
        env = tmp_path / ".env"
        env.write_text("PRESENT=1\n")
        (tmp_path / "real.txt").write_text("here\n")
        diff = "\n".join([
            "+++ b/app.ts",
            "+import x from 'missing-pkg'",
            "+import y from 'react'",
            "+execFile('not-a-real-bin-zz')",
            "+readFile('missing.txt')",
            "+db.from('no_such_table')",
            "+const key = process.env.ABSENT",
            "+const ok = process.env.PRESENT",
        ])
        missing = call(base, "POST", "/api/deps", {"diff": diff, "root": str(tmp_path), "lock": str(lock), "env": str(env)})[1]["missing"]
        assert "missing package missing-pkg" in missing
        assert not any("react" in item for item in missing)
        assert "missing command not-a-real-bin-zz" in missing
        assert "missing path missing.txt" in missing
        assert "missing table no_such_table" in missing
        assert "missing env ABSENT" in missing
        assert not any("PRESENT" in item for item in missing)
        diff_path = tmp_path / "change.diff"
        diff_path.write_text(diff)
        proc_env = os.environ.copy()
        proc_env["PYTHONPATH"] = str(ROOT)
        cli = subprocess.run(
            [sys.executable, "-m", "orchestrator.cli", "--db", str(studio.db_path), "--horse", str(studio.horse),
             "--worktrees", str(studio.worktrees), "--context", str(studio.context_root),
             "check-commit", "--diff", str(diff_path), "--lock", str(lock), "--env", str(env), "--repo", str(tmp_path)],
            cwd=ROOT, env=proc_env, capture_output=True, text=True,
        )
        assert cli.returncode == 1 and "missing-pkg" in cli.stdout
    finally:
        httpd.shutdown()


def test_registry_host_gate_and_policy(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        root = tmp_path / "tree"
        (root / "app" / "(app)" / "barn").mkdir(parents=True)
        (root / "app" / "(app)" / "orphan").mkdir()
        registry = tmp_path / "registry.json"
        rows = [{
            "slug": "barn", "title": "Barn", "icon": "barn", "route": "/barn",
            "nav": {"label": "Barn", "order": 1, "who": "member"},
            "featureFlag": "barn", "tables": ["hay"], "subdomain": True, "adds_to": [],
            "actions": [{"name": "saveHay", "description": "save a row"}],
        }, {
            "slug": "ghost", "title": "Ghost", "icon": "ghost", "route": "/ghost",
            "nav": {"label": "Ghost", "order": 2, "who": "member"},
            "featureFlag": "ghost", "tables": [], "subdomain": False, "adds_to": [],
        }]
        registry.write_text(json.dumps(rows))
        checked = call(base, "POST", "/api/registry/check", {"registry": str(registry), "root": str(root)})[1]
        assert checked["surfaces"]["menu"] == ["barn", "ghost"]
        assert checked["surfaces"]["launcher"] == ["barn", "ghost"]
        assert checked["surfaces"]["rewrite"] == ["barn"]
        assert checked["mismatches"]["folder_without_entry"] == ["orphan"]
        assert checked["mismatches"]["entry_without_folder"] == ["ghost"]
        miss = call(base, "POST", "/api/host", {"host": "nope.horsegpt.com", "registry": str(registry)})[1]
        assert miss["status"] == 404
        hit = call(base, "POST", "/api/host", {
            "host": "barn.horsegpt.com", "registry": str(registry),
            "sign_in": {"host": "www.horsegpt.com", "user": "ada"},
        })[1]
        assert hit["status"] == 200 and hit["path"] == "/barn" and hit["signed_in"] is True
        gate_root = tmp_path / "gate"
        (gate_root / "migrations").mkdir(parents=True)
        (gate_root / "migrations" / "one.sql").write_text("CREATE TABLE hay (id TEXT);\n")
        problems = call(base, "POST", "/api/app-gate", {"root": str(gate_root), "plan": {"mission_fit": "", "tests": ["a", "b"]}})[1]["problems"]
        assert "mission_fit is empty" in problems
        assert "a milestone needs at least 3 tests" in problems
        assert "one.sql: missing undo" in problems
        assert "hay: missing security test" in problems
        (gate_root / "lib").mkdir()
        (gate_root / "lib" / "actions.ts").write_text("export function saveHay() { return 1 }\n")
        (gate_root / "test").mkdir()
        (gate_root / "test" / "actions.test.mjs").write_text("import react from 'react'\n")
        again = call(base, "POST", "/api/app-gate", {
            "root": str(gate_root),
            "plan": {"mission_fit": "helps the barn", "tests": ["a", "b", "c"], "named_tests": ["save"], "ran_tests": []},
        })[1]["problems"]
        assert "action has no screen-free unit test" in again
        assert "named test did not run: save" in again
        assert locked_edit(["test/actions.test.mjs"], ["test/actions.test.mjs"]) == ["test/actions.test.mjs"]
        spec = {"slug": "barn", "table": "hay", "ownership": "member", "stamp": "20261218120000", "columns": [{"name": "name", "type": "text"}]}
        refused = call(base, "POST", "/api/policy", {"spec": spec, "dest": str(tmp_path / "out")})
        assert refused[0] == 400 and "signatures" in refused[1]["error"]
        assert call(base, "POST", "/api/templates/sign", {"seat": "architect", "now": NOW})[0] == 201
        assert call(base, "POST", "/api/templates/sign", {"seat": "security", "now": NOW})[0] == 201
        made = call(base, "POST", "/api/policy", {"spec": spec, "dest": str(tmp_path / "out")})[1]
        migration = open(made["migration"]).read()
        assert "(select auth.uid())" in migration and "ENABLE ROW LEVEL SECURITY" in migration
        assert "CREATE SCHEMA IF NOT EXISTS app_barn" in migration
        assert "CREATE ROLE app_barn_rt" in migration and "platform.data_classes" in migration
        assert "created_at" in migration and "CREATE INDEX" in migration
        assert (tmp_path / "out" / "undo").is_dir()
        assert "export type" in open(made["types"]).read()
        proof = open(made["test"]).read()
        assert "owner sees" in proof and "stranger sees none" in proof and "anonymous" in proof and "another group" in proof
        assert "another app role is refused" in proof and "payment schemas" in proof
        child = dict(spec, table="child_riders", ownership="shared_read")
        blocked = call(base, "POST", "/api/policy", {"spec": child, "dest": str(tmp_path / "child")})
        assert blocked[0] == 400 and "shared_read" in blocked[1]["error"]
        shared = dict(spec, table="breeds", ownership="shared_read")
        shared_made = call(base, "POST", "/api/policy", {"spec": shared, "dest": str(tmp_path / "shared")})
        assert shared_made[0] == 201
        group = dict(spec, ownership="group", table="shifts")
        assert call(base, "POST", "/api/policy", {"spec": group, "dest": str(tmp_path / "group")})[0] == 201
    finally:
        httpd.shutdown()
