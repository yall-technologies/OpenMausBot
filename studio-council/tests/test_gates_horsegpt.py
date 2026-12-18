"""A fixture milestone fails the app gate for the five HorseGPT-ready checks."""

from tests.test_inbox_live import boot, call


def test_gates_horsegpt(tmp_path):
    _studio, httpd, base = boot(tmp_path)
    try:
        root = tmp_path / "gate"
        (root / "migrations").mkdir(parents=True)
        (root / "migrations" / "one.sql").write_text("CREATE TABLE hay (id TEXT);\n")
        (root / "lib").mkdir()
        (root / "lib" / "actions.ts").write_text("export function saveHay() { return 1 }\n")
        problems = call(base, "POST", "/api/app-gate", {
            "root": str(root),
            "plan": {"mission_fit": "", "tests": ["a", "b"], "named_tests": ["save"], "ran_tests": []},
        })[1]["problems"]
        assert "one.sql: missing undo" in problems
        assert "hay: missing security test" in problems
        assert "a milestone needs at least 3 tests" in problems
        assert "action has no screen-free unit test" in problems
        assert "mission_fit is empty" in problems
    finally:
        httpd.shutdown()
