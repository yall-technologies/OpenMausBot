"""Milestone gate for a fixture app: undo, security test, tests, and mission fit."""

import json
from pathlib import Path


def gate(root: Path, plan: dict) -> list[str]:
    problems = []
    fit = (plan.get("mission_fit") or "").strip()
    if not fit:
        problems.append("mission_fit is empty")
    tests = plan.get("tests") or []
    if len(tests) < 3:
        problems.append("a milestone needs at least 3 tests")
    migrations = root / "migrations"
    if migrations.is_dir():
        for migration in sorted(migrations.glob("*.sql")):
            undo = root / "undo" / f"UNDO_{migration.name}"
            if not undo.is_file():
                problems.append(f"{migration.name}: missing undo")
            text = migration.read_text()
            for line in text.splitlines():
                if line.upper().split()[:2] != ["CREATE", "TABLE"]:
                    continue
                table = line.split()[2].strip("(").split(".")[-1]
                proof = root / "test" / f"rls_{table}.mjs"
                if not proof.is_file():
                    problems.append(f"{table}: missing security test")
                    continue
                body = proof.read_text()
                for phrase in ("owner sees", "stranger sees none", "anonymous refused"):
                    if phrase not in body:
                        problems.append(f"{table}: security test missing {phrase}")
    actions = root / "lib" / "actions.ts"
    if actions.is_file():
        unit = root / "test" / "actions.test.mjs"
        body = unit.read_text() if unit.is_file() else ""
        if "actions" not in body or "react" in body:
            problems.append("action has no screen-free unit test")
    named = plan.get("named_tests") or []
    ran = set(plan.get("ran_tests") or [])
    for name in named:
        if name not in ran:
            problems.append(f"named test did not run: {name}")
    return problems


def locked_edit(changed: list[str], locked: list[str]) -> list[str]:
    return [path for path in changed if path in locked]
