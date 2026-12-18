"""Mini-app shape, blocks, billing, install audit, and the catalog on a scratch tree."""

import json
import sys

from orchestrator.app_gate import gate, locked_edit
from orchestrator.catalog import SHELVES, add_component, add_term, rebuild
from orchestrator.host_map import CookieJar, rewrite
from tests.test_inbox_live import NOW, boot, call

MIGRATION = """CREATE SCHEMA app_barn;
CREATE ROLE app_barn_rt;
INSERT INTO platform.apps (slug) VALUES ('barn');
CREATE TABLE app_barn.hay (
  id text,
  name text
);
ALTER TABLE app_barn.hay ENABLE ROW LEVEL SECURITY;
CREATE POLICY hay_read ON hay USING ((select auth.uid()) = created_by);
CREATE INDEX hay_created_by ON app_barn.hay (created_by);
INSERT INTO platform.data_classes (table_name, class) VALUES ('hay', 'member');
"""


def _good(root):
    (root / "app" / "(app)" / "barn").mkdir(parents=True)
    (root / "app" / "(app)" / "barn" / "page.tsx").write_text(
        'import { Button } from "components/ui/button"\nexport function Page() { return Button }\n'
    )
    (root / "components" / "ui").mkdir(parents=True)
    (root / "components" / "ui" / "button.tsx").write_text("export const Button = true\n")
    (root / "components" / "barn").mkdir(parents=True)
    (root / "components" / "barn" / "note.tsx").write_text("export const Note = true\n")
    (root / "lib" / "barn").mkdir(parents=True)
    (root / "lib" / "barn" / "actions.ts").write_text(
        "import { z } from 'zod'\nconst Input = z.object({ name: z.string() })\nexport function saveHay(input: Input) { return input }\n"
    )
    (root / "lib" / "barn" / "list.ts").write_text("export const rows = db.select('name').limit(20)\n")
    (root / "migrations").mkdir()
    (root / "migrations" / "20261218120000_horsegpt_barn.sql").write_text(MIGRATION)
    (root / "undo").mkdir()
    (root / "undo" / "UNDO_20261218120000_horsegpt_barn.sql").write_text("DROP TABLE app_barn.hay;\n")
    (root / "test").mkdir()
    (root / "test" / "rls_barn.mjs").write_text("owner sees\nstranger sees none\nanonymous refused\n")
    (root / "e2e").mkdir()
    (root / "e2e" / "barn.spec.ts").write_text("test('barn')\n")
    (root / "unit").mkdir()
    (root / "unit" / "barn-save.test.mjs").write_text("empty oversized wrong type another user\n")
    (root / "run" / "help").mkdir(parents=True)
    (root / "run" / "alerts.json").write_text("{}\n")
    (root / "run" / "runbook.md").write_text("run\n")
    (root / "run" / "release.md").write_text("note\n")
    (root / "run" / "help" / "find.md").write_text("find\n")
    (root / "_studio").mkdir()
    for name in ("brief.md", "work_order.json", "gate.txt"):
        (root / "_studio" / name).write_text("paper\n")
    (root / ".gitignore").write_text("_studio\n")
    registry = [{
        "slug": "barn", "title": "Barn", "icon": "barn", "route": "/barn",
        "nav": {"label": "Barn", "order": 1, "who": "member"},
        "featureFlag": "barn", "tables": ["hay"], "adds_to": ["hay"],
        "actions": [{"name": "saveHay", "description": "save a row"}],
    }]
    path = root / "registry.json"
    path.write_text(json.dumps(registry))
    return path


def test_shape_accepts_a_complete_app_and_refuses_each_hole(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        root = tmp_path / "app"
        registry = _good(root)
        plan = {"tests": ["security rls", "click find", "unit save"], "mission_fit": "barn"}
        assert call(base, "POST", "/api/shape", {"root": str(root), "registry": str(registry), "plan": plan})[1]["problems"] == []
        stray = tmp_path / "stray"
        reg = _good(stray)
        (stray / "notes" / "page.tsx").parent.mkdir()
        (stray / "notes" / "page.tsx").write_text("export function Page() { return null }\n")
        assert any("page outside" in item for item in call(base, "POST", "/api/shape", {"root": str(stray), "registry": str(reg), "plan": plan})[1]["problems"])
        shared = tmp_path / "shared"
        reg = _good(shared)
        (shared / "app" / "(app)" / "vet").mkdir(parents=True)
        (shared / "app" / "(app)" / "vet" / "page.tsx").write_text('import { Note } from "components/barn/note"\nexport function Page() { return Note }\n')
        data = json.loads(reg.read_text())
        data.append({**data[0], "slug": "vet", "route": "/vet", "actions": data[0]["actions"]})
        reg.write_text(json.dumps(data))
        (shared / "lib" / "vet").mkdir()
        (shared / "lib" / "vet" / "actions.ts").write_text((shared / "lib" / "barn" / "actions.ts").read_text())
        (shared / "test" / "rls_vet.mjs").write_text("owner sees\nstranger sees none\nanonymous refused\n")
        (shared / "e2e" / "vet.spec.ts").write_text("test\n")
        (shared / "unit" / "vet-save.test.mjs").write_text("empty oversized wrong type another user\n")
        problems = call(base, "POST", "/api/shape", {"root": str(shared), "registry": str(reg), "plan": plan})[1]["problems"]
        assert any("two apps" in item or "outside its app" in item for item in problems)
        logic = tmp_path / "logic"
        reg = _good(logic)
        (logic / "lib" / "stray.ts").write_text("export const n = 1\n")
        assert any("logic outside" in item for item in call(base, "POST", "/api/shape", {"root": str(logic), "registry": str(reg), "plan": plan})[1]["problems"])
        for name in ("alerts.json", "runbook.md", "release.md"):
            hole = tmp_path / name
            reg = _good(hole)
            (hole / "run" / name).unlink()
            assert any(name in item for item in call(base, "POST", "/api/shape", {"root": str(hole), "registry": str(reg), "plan": plan})[1]["problems"])
        help_hole = tmp_path / "help"
        reg = _good(help_hole)
        (help_hole / "run" / "help" / "find.md").unlink()
        assert any("help" in item for item in call(base, "POST", "/api/shape", {"root": str(help_hole), "registry": str(reg), "plan": plan})[1]["problems"])
        copy = tmp_path / "copy"
        reg = _good(copy)
        migration = copy / "migrations" / "20261218120000_horsegpt_barn.sql"
        migration.write_text(migration.read_text() + "CREATE TABLE app_barn.people (id text);\n")
        assert any("people" in item for item in call(base, "POST", "/api/shape", {"root": str(copy), "registry": str(reg), "plan": plan})[1]["problems"])
        closed = tmp_path / "closed"
        reg = _good(closed)
        (closed / "lib" / "barn" / "cheat.ts").write_text("const q = horsegpt_lockbox.rows\n")
        assert any("closed schema" in item for item in call(base, "POST", "/api/shape", {"root": str(closed), "registry": str(reg), "plan": plan})[1]["problems"])
        missing_col = tmp_path / "col"
        reg = _good(missing_col)
        (missing_col / "lib" / "barn" / "list.ts").write_text("export const rows = db.select('nope').limit(1)\n")
        assert any("missing column nope" in item for item in call(base, "POST", "/api/shape", {"root": str(missing_col), "registry": str(reg), "plan": plan})[1]["problems"])
        bare = tmp_path / "bare"
        reg = _good(bare)
        sql = (bare / "migrations" / "20261218120000_horsegpt_barn.sql").read_text().replace("ENABLE ROW LEVEL SECURITY", "")
        (bare / "migrations" / "20261218120000_horsegpt_barn.sql").write_text(sql)
        assert any("rls" in item for item in call(base, "POST", "/api/shape", {"root": str(bare), "registry": str(reg), "plan": plan})[1]["problems"])
        unpaged = tmp_path / "page"
        reg = _good(unpaged)
        (unpaged / "lib" / "barn" / "all.ts").write_text("export const rows = db.select('name')\n")
        assert any("unpaged" in item for item in call(base, "POST", "/api/shape", {"root": str(unpaged), "registry": str(reg), "plan": plan})[1]["problems"])
        ruled = tmp_path / "rule"
        reg = _good(ruled)
        (ruled / "app" / "(app)" / "barn" / "page.tsx").write_text("export function Page() { if (1) { return 1 } }\n")
        assert any("page holds a rule" in item for item in call(base, "POST", "/api/shape", {"root": str(ruled), "registry": str(reg), "plan": plan})[1]["problems"])
        react = tmp_path / "react"
        reg = _good(react)
        (react / "lib" / "barn" / "actions.ts").write_text("import react from 'react'\nexport function saveHay() { return 1 }\n")
        assert any("react" in item for item in call(base, "POST", "/api/shape", {"root": str(react), "registry": str(reg), "plan": plan})[1]["problems"])
        short = {"tests": ["only one", "two"], "mission_fit": "barn"}
        assert any("at least 3" in item for item in call(base, "POST", "/api/shape", {"root": str(root), "registry": str(registry), "plan": short})[1]["problems"])
        assert gate(root, {"mission_fit": "barn", "tests": ["a", "b"], "named_tests": ["save"], "ran_tests": []})
        assert locked_edit(["unit/barn-save.test.mjs"], ["unit/barn-save.test.mjs"])
        no_adds = tmp_path / "adds"
        reg = _good(no_adds)
        rows = json.loads(reg.read_text())
        del rows[0]["adds_to"]
        reg.write_text(json.dumps(rows))
        assert any("adds_to" in item for item in call(base, "POST", "/api/shape", {"root": str(no_adds), "registry": str(reg), "plan": plan})[1]["problems"])
        indexed = tmp_path / "index"
        reg = _good(indexed)
        sql_path = indexed / "migrations" / "20261218120000_horsegpt_barn.sql"
        sql_path.write_text(sql_path.read_text().replace("CREATE INDEX hay_created_by ON app_barn.hay (created_by);\n", ""))
        assert any("index" in item for item in call(base, "POST", "/api/shape", {"root": str(indexed), "registry": str(reg), "plan": plan})[1]["problems"])
        writer = tmp_path / "writer"
        reg = _good(writer)
        (writer / "app" / "(app)" / "barn" / "page.tsx").write_text("export function Page() { return db.from('hay') }\n")
        assert any("writes the database" in item for item in call(base, "POST", "/api/shape", {"root": str(writer), "registry": str(reg), "plan": plan})[1]["problems"])
        rows = [{"slug": "barn", "subdomain": True}]
        assert rewrite("barn.horsegpt.com", rows)["path"] == "/barn"
        assert rewrite("nope.horsegpt.com", rows)["status"] == 404
        jar = CookieJar()
        jar.sign_in("www.horsegpt.com", "ada")
        assert jar.signed_in("barn.horsegpt.com") is True
    finally:
        httpd.shutdown()


def test_blocks_billing_cards_and_catalog(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        proof = f"{sys.executable} -c \"raise SystemExit(0)\""
        assert call(base, "POST", "/api/blocks", {"name": "timed-job", "state": "not_yet", "pattern": "patterns/job.py", "proof": proof, "owner": "ops"})[0] == 201
        used = call(base, "POST", "/api/blocks/use", {"name": "timed-job", "now": NOW})[1]
        assert used["state"] == "not_yet" and used["item"]
        again = call(base, "POST", "/api/blocks/use", {"name": "timed-job", "now": NOW})[1]
        assert again["item"] == used["item"]
        assert call(base, "POST", "/api/blocks/use", {"name": "missing", "now": NOW})[0] == 400
        proved = call(base, "POST", "/api/blocks/prove", {"name": "timed-job"})[1]
        assert proved["state"] == "ready" and proved["passed"] is True
        assert call(base, "POST", "/api/api-call", {"actor": "", "owner": "ada"})[1]["status"] == 401
        assert call(base, "POST", "/api/api-call", {"actor": "bea", "owner": "ada"})[1]["status"] == 403
        assert call(base, "POST", "/api/api-call", {"actor": "ada", "owner": "ada"})[1]["status"] == 200
        assert call(base, "POST", "/api/jobs", {"job": "night", "key": "once", "actor": "stranger", "now": NOW})[0] == 400
        assert call(base, "POST", "/api/jobs", {"job": "night", "key": "once", "actor": "ops", "now": NOW})[1]["ran"] is True
        assert call(base, "POST", "/api/jobs", {"job": "night", "key": "once", "actor": "ops", "now": NOW})[1]["ran"] is False
        assert call(base, "POST", "/api/outbox", {"recipient": "ada", "body": "hello", "now": NOW})[1]["sent"] is True
        assert call(base, "POST", "/api/outbox", {"recipient": "ada", "body": "hello", "now": NOW})[1]["sent"] is False
        assert call(base, "POST", "/api/outbox", {"recipient": "bea", "body": "hello", "opt_out": True, "now": NOW})[1]["sent"] is False
        assert call(base, "POST", "/api/service-events", {"signature_ok": 0, "fingerprint": "a"})[0] == 400
        assert call(base, "POST", "/api/service-events", {"signature_ok": 1, "fingerprint": "a"})[1]["applied"] is True
        assert call(base, "POST", "/api/service-events", {"signature_ok": 1, "fingerprint": "a"})[1]["applied"] is False
        saved = call(base, "POST", "/api/files", {"owner": "ada", "name": "photo.png", "kind": "png", "bytes": 10})[1]
        assert call(base, "POST", "/api/files", {"owner": "ada", "name": "big.png", "kind": "png", "bytes": 5000})[0] == 400
        assert call(base, "POST", "/api/files", {"read": True, "actor": "", "id": saved["id"]})[0] == 400
        assert call(base, "POST", "/api/files", {"read": True, "actor": "bea", "id": saved["id"]})[0] == 400
        assert call(base, "POST", "/api/files", {"read": True, "actor": "ada", "id": saved["id"]})[0] == 200
        assert call(base, "POST", "/api/billing", {"account": "ada", "state": "trial", "via": "new", "now": NOW})[0] == 400
        states = ("trial", "upgrade", "downgrade", "failed_payment", "cancel", "refund")
        last = []
        for state in states:
            last = call(base, "POST", "/api/billing", {"account": "ada", "state": state, "via": "existing", "now": NOW})[1]["life"]
        assert last == list(states)
        assert call(base, "POST", "/api/payouts", {"account": "ada", "kind": "sandbox", "now": NOW})[0] == 201
        assert call(base, "POST", "/api/payouts", {"account": "ada", "kind": "dispute", "now": NOW})[0] == 201
        steps = "Add the wildcard record for *.horsegpt.com and the wildcard domain in Vercel."
        first = call(base, "POST", "/api/cards", {"name": "wildcard-dns", "steps": steps, "now": NOW})[1]
        second = call(base, "POST", "/api/cards", {"name": "wildcard-dns", "steps": steps, "now": NOW})[1]
        assert first["asked"] is True and second["asked"] is False
        assert sum(1 for row in studio.inbox.outs("owner") if steps in row["body"]) == 1
        for name in ("sending-account", "inbound-account", "payment-account", "payout-identity", "video-vendor"):
            assert call(base, "POST", "/api/cards", {"name": name, "steps": f"Set {name} once", "now": NOW})[1]["asked"] is True
        assert "missing key MAIL_KEY" in call(base, "POST", "/api/secrets", {"entry": {"secrets": ["MAIL_KEY"]}, "env": {}})[1]["error"]
        assert "in code" in call(base, "POST", "/api/secrets", {"entry": {"secrets": ["MAIL_KEY"]}, "env": {"MAIL_KEY": "1"}, "code": "MAIL_KEY"})[1]["error"]
        assert call(base, "POST", "/api/red-first", {"name": "save", "argv": [sys.executable, "-c", "raise SystemExit(0)"], "now": NOW})[1]["sent_back"] is True
        red = call(base, "POST", "/api/red-first", {"name": "save", "argv": [sys.executable, "-c", "raise SystemExit(10)"], "now": NOW})[1]
        assert red["sent_back"] is False and red["seen_red_at"] == NOW
        blank = tmp_path / "install"
        assert call(base, "POST", "/api/install", {"root": str(blank)})[1]["problems"]
        ready = tmp_path / "ready"
        (ready / "icons").mkdir(parents=True)
        (ready / "manifest.webmanifest").write_text(json.dumps({"icons": [{"src": "icons/icon-192.png"}]}))
        (ready / "offline.html").write_text("offline\n")
        (ready / "icons" / "icon-192.png").write_bytes(b"png")
        assert call(base, "POST", "/api/install", {"root": str(ready)})[1]["problems"] == []
        heard = call(base, "POST", "/api/live", {"room": "barn", "body": "hay", "now": NOW})[1]["listeners"]
        assert heard[0][0]["body"] == "hay" and heard[1][0]["body"] == "hay"
        assert call(base, "POST", "/api/promote", {"slug": "barn", "now": NOW})[0] == 201
        catalog_path = tmp_path / "catalog.json"
        built = call(base, "POST", "/api/catalog", {"path": str(catalog_path), "goal": "features", "recorded": []})[1]
        titles = {shelf["title"] for shelf in built["shelves"]}
        assert len(SHELVES) == 10 and {shelf["title"] for shelf in SHELVES} <= titles
        assert built["missing"] == ["features"]
        changed = call(base, "POST", "/api/catalog", {"path": str(catalog_path), "goal": "owner", "recorded": ["owner"]})[1]
        assert changed["missing"] == []
        catalog = rebuild(tmp_path / "other.json")
        add_term(catalog, "barn", "a building")
        try:
            add_term(catalog, "barn", "a color")
            raised = False
        except ValueError:
            raised = True
        assert raised
        add_component(catalog, "button", "components/ui/button.tsx")
        try:
            add_component(catalog, "button", "components/barn/button.tsx")
            raised = False
        except ValueError as exc:
            raised = "components/ui/button.tsx" in str(exc)
        assert raised
    finally:
        httpd.shutdown()
