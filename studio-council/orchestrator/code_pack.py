"""Code evidence pack for engineering and architect. No model calls."""

import ast
import re
from pathlib import Path

TOKEN_BUDGET = 6000


def _signature(node: ast.AST) -> str:
    if isinstance(node, ast.FunctionDef):
        args = [arg.arg for arg in node.args.args]
        return f"{node.name}({', '.join(args)})"
    if isinstance(node, ast.ClassDef):
        return f"class {node.name}"
    return ""


def file_facts(path: Path) -> dict:
    text = path.read_text()
    names = []
    if path.suffix == ".py":
        tree = ast.parse(text)
        names = [sig for sig in (_signature(node) for node in tree.body) if sig]
    else:
        names = re.findall(r"^(?:export )?(?:async )?(?:function|class) (\w+(?:\([^)]*\))?)", text, re.M)
    return {"path": str(path), "names": names, "bytes": path.stat().st_size}


def table_facts(conn, table: str) -> dict:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table):
        raise ValueError(f"refused table name {table}")
    columns = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
    return {"table": table, "columns": columns, "policies": []}


def sibling_example(folder: Path, skip: Path) -> str | None:
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path == skip:
            continue
        text = path.read_text(errors="ignore")
        if len(text.splitlines()) < 150:
            return text
    return None


def build_pack(files: list[Path], tables: list[str], conn, tests: list[str]) -> dict:
    facts = [file_facts(path) for path in files]
    example = sibling_example(files[0].parent, files[0]) if files else None
    pack = {
        "files": facts,
        "tables": [table_facts(conn, name) for name in tables],
        "example": example,
        "tests": tests,
    }
    words = len(str(pack).split())
    if words > TOKEN_BUDGET:
        pack["example"] = None
        pack["outline"] = [fact["path"] for fact in facts]
    pack["tokens"] = len(str(pack).split())
    return pack


def known_paths(pack: dict) -> set[str]:
    return {fact["path"] for fact in pack["files"]}


def pack_text(pack: dict) -> str:
    lines = ["## Code pack"]
    for fact in pack["files"]:
        lines.append(f"{fact['path']} signatures {', '.join(fact['names'])} size {fact['bytes']}")
    for table in pack["tables"]:
        lines.append(f"table {table['table']} columns {', '.join(table['columns'])}")
    if pack.get("example"):
        lines.append("Sibling example:")
        lines.append(pack["example"])
    return "\n".join(lines)
