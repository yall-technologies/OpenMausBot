"""Layout, run files, and migration text for a fixture mini app."""

import re
from pathlib import Path

from orchestrator.db.shape_sql import copies_shared_table

SHARED = {"people", "animals", "barns", "memberships", "notifications"}
BAD_INPUT = ("empty", "oversized", "wrong type", "another user")


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def shape(root: Path, registry: list[dict], plan: dict | None = None) -> list[str]:
    problems: list[str] = []
    slugs = {row["slug"] for row in registry}
    by_slug = {row["slug"]: row for row in registry}
    for row in registry:
        if "adds_to" not in row:
            problems.append(f"{row['slug']}: missing adds_to")
        for action in row.get("actions") or []:
            if not action.get("name") or not action.get("description"):
                problems.append(f"{row['slug']}: action needs a description")
    for page in root.rglob("page.tsx"):
        parts = page.relative_to(root).parts
        if len(parts) < 4 or parts[0] != "app" or parts[1] != "(app)" or parts[2] not in slugs:
            problems.append(f"{_rel(root, page)}: page outside app/(app)/<slug>")
        text = page.read_text()
        if re.search(r"\bif\s*\(", text):
            problems.append(f"{_rel(root, page)}: page holds a rule")
        if ".from(" in text or "supabase" in text:
            problems.append(f"{_rel(root, page)}: page writes the database")
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = _rel(root, path)
        if rel.startswith("lib/") and ("from 'react'" in path.read_text() or 'from "react"' in path.read_text() or "from '../app" in path.read_text() or 'from "../app' in path.read_text()):
            problems.append(f"{rel}: lib imports react or a page")
        if rel.startswith("lib/") and path.suffix in {".ts", ".tsx"} and path.name != "actions.ts":
            slug = rel.split("/")[1] if rel.count("/") else ""
            if slug not in slugs and path.name != "ai.ts":
                problems.append(f"{rel}: logic outside lib/<slug>")
        text = path.read_text(errors="replace")
        if any(closed in text for closed in ("horsegpt_lockbox", "yalls_id")):
            problems.append(f"{rel}: closed schema")
        if rel.startswith("lib/") and ".select(" in text and ".limit(" not in text and ".range(" not in text:
            problems.append(f"{rel}: unpaged list")
        for column in re.findall(r"\.select\(\s*['\"](\w+)['\"]", text):
            if column not in _columns(root):
                problems.append(f"{rel}: missing column {column}")
    _components(root, problems)
    _files(root, slugs, problems)
    _sql(root, slugs, problems)
    _actions(root, by_slug, problems)
    if plan is not None:
        tests = plan.get("tests") or []
        if len(tests) < 3:
            problems.append("a milestone needs at least 3 tests")
        if (root / "migrations").is_dir() and not any("security" in name for name in tests):
            problems.append("a table change needs a security test")
        if any(root.rglob("page.tsx")) and not any("click" in name for name in tests):
            problems.append("a screen needs a click-through test")
    return problems


def _components(root: Path, problems: list[str]) -> None:
    users: dict[str, set[str]] = {}
    for page in root.rglob("page.tsx"):
        parts = page.relative_to(root).parts
        if len(parts) < 3:
            continue
        slug = parts[2]
        for imported in re.findall(r"from ['\"]([^'\"]+)['\"]", page.read_text()):
            if "/components/" not in f"/{imported}" and not imported.startswith("components/"):
                continue
            users.setdefault(imported, set()).add(slug)
            home = imported.split("components/", 1)[-1].split("/", 1)[0]
            if home not in {"ui", "shared"} and home != slug:
                problems.append(f"{imported}: component used outside its app")
    for imported, slugs in users.items():
        home = imported.split("components/", 1)[-1].split("/", 1)[0]
        if len(slugs) > 1 and home not in {"ui", "shared"}:
            problems.append(f"{imported}: used by two apps")


def _files(root: Path, slugs: set[str], problems: list[str]) -> None:
    ignore = root / ".gitignore"
    if not ignore.is_file() or "_studio" not in ignore.read_text():
        problems.append("_studio is not git-ignored")
    for name in ("brief.md", "work_order.json", "gate.txt"):
        if not (root / "_studio" / name).is_file():
            problems.append(f"_studio/{name} missing")
    for slug in slugs:
        if not (root / "test" / f"rls_{slug}.mjs").is_file():
            problems.append(f"rls_{slug}.mjs missing")
        elif not all(phrase in (root / "test" / f"rls_{slug}.mjs").read_text() for phrase in ("owner sees", "stranger sees none", "anonymous refused")):
            problems.append(f"rls_{slug}.mjs missing a proof")
        if not (root / "e2e" / f"{slug}.spec.ts").is_file():
            problems.append(f"{slug}.spec.ts missing")
        if not list((root / "unit").glob(f"{slug}-*.test.mjs")) if (root / "unit").is_dir() else True:
            problems.append(f"{slug} unit test missing")
        unit = next((root / "unit").glob(f"{slug}-*.test.mjs"), None) if (root / "unit").is_dir() else None
        if unit is None or any(phrase not in unit.read_text() for phrase in BAD_INPUT):
            problems.append(f"{slug}: bad-input test missing")
    problems.extend(missing_run_files(root))


def missing_run_files(root: Path) -> list[str]:
    missing = []
    for name in ("alerts.json", "runbook.md", "release.md"):
        if not (root / "run" / name).is_file():
            missing.append(f"run/{name} missing")
    help_dir = root / "run" / "help"
    if not help_dir.is_dir() or not list(help_dir.glob("*.md")):
        missing.append("run/help article missing")
    return missing


def _sql(root: Path, slugs: set[str], problems: list[str]) -> None:
    folder = root / "migrations"
    if not folder.is_dir():
        return
    for migration in folder.glob("*.sql"):
        text = migration.read_text()
        undo = root / "undo" / f"UNDO_{migration.name}"
        if not undo.is_file():
            problems.append(f"{migration.name}: missing undo")
        stamp = migration.name.split("_", 1)[0]
        if not (len(stamp) == 14 and stamp.isdigit()):
            problems.append(f"{migration.name}: timestamp")
        for slug in slugs:
            if f"app_{slug}" not in text or f"app_{slug}_rt" not in text:
                problems.append(f"{slug}: missing schema or role")
        if "ENABLE ROW LEVEL SECURITY" not in text or "CREATE POLICY" not in text or "data_classes" not in text:
            problems.append(f"{migration.name}: missing rls, policy, or data class")
        if "platform.apps" not in text:
            problems.append(f"{migration.name}: missing platform.apps")
        if "CREATE INDEX" not in text:
            problems.append(f"{migration.name}: missing policy index")
        for name in SHARED:
            if copies_shared_table(text, name):
                problems.append(f"copies shared table {name}")


def _actions(root: Path, by_slug: dict, problems: list[str]) -> None:
    for slug, row in by_slug.items():
        actions = root / "lib" / slug / "actions.ts"
        if not actions.is_file():
            problems.append(f"{slug}: actions.ts missing")
            continue
        text = actions.read_text()
        if "z.object" not in text or "react" in text.lower():
            problems.append(f"{slug}: actions need zod and no react")
        listed = {action["name"]: action.get("description") for action in row.get("actions") or []}
        for name in re.findall(r"export function (\w+)", text):
            if not listed.get(name):
                problems.append(f"{slug}: {name} missing from the registry")


def _columns(root: Path) -> set[str]:
    found = {"id", "created_at", "updated_at", "created_by"}
    folder = root / "migrations"
    if not folder.is_dir():
        return found
    for migration in folder.glob("*.sql"):
        found.update(re.findall(r"^\s+(\w+)\s+", migration.read_text(), re.M))
    return found
