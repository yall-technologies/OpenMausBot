"""A commit may name only packages, commands, paths, tables, and env keys that exist."""

import json
import re
import shutil
import sqlite3
from pathlib import Path

from orchestrator.db.quality_store import table_names

IMPORT = re.compile(r"""(?:from|import)\s+['\"]([^'\"]+)['\"]|require\(\s*['\"]([^'\"]+)['\"]\s*\)""")
COMMAND = re.compile(r"""(?:execFile|spawn|exec)\(\s*['\"]([^'\"]+)['\"]""")
READ = re.compile(r"""readFile\(\s*['\"]([^'\"]+)['\"]\s*\)""")
TABLE = re.compile(r"""\.from\(\s*['\"]([A-Za-z_][A-Za-z0-9_]*)['\"]|\bFROM\s+([A-Za-z_][A-Za-z0-9_]*)\b""")
ENV = re.compile(r"""process\.env\.([A-Z][A-Z0-9_]*)""")


def _added(diff: str) -> list[str]:
    lines = []
    for line in diff.splitlines():
        if line.startswith("+++") or line.startswith("---"):
            continue
        if line.startswith("+"):
            lines.append(line[1:])
    return lines


def _package(spec: str) -> str | None:
    if not spec or spec.startswith(".") or spec.startswith("/"):
        return None
    parts = spec.split("/")
    if spec.startswith("@"):
        return "/".join(parts[:2])
    return parts[0]


def _lock_names(path: Path) -> set[str]:
    data = json.loads(path.read_text())
    names = set(data.get("dependencies", {})) | set(data.get("devDependencies", {}))
    return names


def _env_names(path: Path) -> set[str]:
    names = set()
    for line in path.read_text().splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        names.add(line.split("=", 1)[0].strip())
    return names


def missing(diff: str, root: Path, lock_path: Path, conn: sqlite3.Connection, env_path: Path) -> list[str]:
    packages = _lock_names(lock_path)
    env_names = _env_names(env_path)
    tables = table_names(conn)
    problems = []
    for line in _added(diff):
        for left, right in IMPORT.findall(line):
            name = _package(left or right)
            if name and name not in packages:
                problems.append(f"missing package {name}")
        for command in COMMAND.findall(line):
            if shutil.which(command) is None and not (root / command).exists():
                problems.append(f"missing command {command}")
        for rel in READ.findall(line):
            if not (root / rel).is_file():
                problems.append(f"missing path {rel}")
        for left, right in TABLE.findall(line):
            name = left or right
            if name not in tables:
                problems.append(f"missing table {name}")
        for key in ENV.findall(line):
            if key not in env_names:
                problems.append(f"missing env {key}")
    return problems
