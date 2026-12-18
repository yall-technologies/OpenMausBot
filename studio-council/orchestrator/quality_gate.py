"""Line, clone, raw-control, and import rules for a fixture app tree."""

import json
import re
from pathlib import Path

SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".css"}
TOKEN = re.compile(r"[A-Za-z0-9_]+|===|!==|=>")
RAW = ("<button", "<input", "<select", "<dialog")
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
PX = re.compile(r"\b\d+px\b")
SKIP = {"node_modules", ".git", "undo"}


def code_lines(text: str) -> list[str]:
    kept = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "/*", "*", "*/")):
            continue
        kept.append(stripped)
    return kept


def files(root: Path) -> list[Path]:
    found = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in SUFFIXES:
            continue
        if any(part in SKIP for part in path.relative_to(root).parts):
            continue
        found.append(path)
    return found


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _windows(text: str, size: int) -> set[tuple[str, ...]]:
    tokens = TOKEN.findall(text)
    return {tuple(tokens[index:index + size]) for index in range(0, max(0, len(tokens) - size + 1))}


def _functions(text: str) -> list[dict]:
    found = []
    for match in re.finditer(r"function\s+\w+\s*\(([^)]*)\)\s*\{", text):
        params = [part.strip() for part in match.group(1).split(",") if part.strip()]
        depth = 0
        max_depth = 0
        body = []
        for char in text[match.end() - 1:]:
            if char == "{":
                depth += 1
                max_depth = max(max_depth, depth)
            elif char == "}":
                depth -= 1
                if depth == 0:
                    break
            body.append(char)
        source = "".join(body)
        complexity = len(re.findall(r"\b(?:if|for|while|case)\b|&&|\|\|", source))
        found.append({
            "params": len(params),
            "lines": len(code_lines(source)),
            "depth": max(0, max_depth - 1),
            "complexity": complexity,
        })
    return found


def run_quality(root: Path, changed: list[str] | None = None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    violations: list[dict] = []
    seen_windows: dict[tuple[str, ...], str] = {}
    exports: dict[str, str] = {}
    texts: dict[str, str] = {}
    counts = {"21": 0, "22": 0, "23": 0, "25": 0, "35": 0, "41": 0}
    changed_set = set(changed or [])

    def add(path: str, rule: str, count: int = 1, warn: bool = False) -> None:
        violations.append({"file": path, "rule": rule, "count": count})
        line = f"{path}: {rule}"
        if warn:
            warnings.append(line)
        else:
            errors.append(line)

    for path in files(root):
        rel = _rel(root, path)
        text = path.read_text(encoding="utf-8", errors="replace")
        texts[rel] = text
        lines = code_lines(text)
        if len(lines) > 300:
            add(rel, "max-lines", len(lines))
        elif len(lines) > 250:
            add(rel, "max-lines-warn", len(lines), warn=True)
        components = re.findall(r"export function ([A-Z]\w*)", text)
        if len(components) > 1:
            add(rel, "multi-comp", len(components))
        if any(mark in text for mark in RAW) and "/components/ui/" not in f"/{rel}" and not rel.startswith("components/ui/"):
            add(rel, "raw-control")
            counts["21"] += 1
        if path.suffix == ".css" and "tokens" not in rel and "globals.css" not in rel and (HEX.search(text) or PX.search(text)):
            add(rel, "off-token")
            counts["22"] += 1
        if path.suffix in {".ts", ".tsx", ".js", ".jsx"} and "globals.css" not in rel and (HEX.search(text) or PX.search(text)):
            add(rel, "off-token")
            counts["22"] += 1
        if changed is None or rel in changed_set:
            if re.search(r"\bany\b|@ts-ignore|\bTODO\b|\bFIXME\b", text):
                add(rel, "slop")
        if not rel.endswith("lib/ai.ts") and re.search(r"from ['\"]openai['\"]|generateText\(", text):
            add(rel, "ai-outside")
            counts["25"] += 1
        if "/lib/" not in f"/{rel}" and not rel.endswith("actions.ts") and re.search(r"\bsupabase\b|\.from\(\s*['\"]", text):
            add(rel, "db-write")
        if re.search(r"const\s+\w+\s*=\s*\[", text) and text.count("{") >= 3:
            add(rel, "typed-list")
            counts["23"] += 1
        for fn in _functions(text):
            if fn["lines"] > 50:
                add(rel, "function-lines", fn["lines"])
            if fn["params"] > 4:
                add(rel, "function-params", fn["params"])
            if fn["depth"] > 3:
                add(rel, "function-depth", fn["depth"])
            if fn["complexity"] > 10:
                add(rel, "function-complexity", fn["complexity"])
        for name in re.findall(r"export (?:function|const) (\w+)", text):
            exports.setdefault(name, rel)
        cloned = False
        for size in (60, 50):
            for window in _windows(text, size):
                key = (size, window)
                other = seen_windows.get(key)
                if other and other != rel and (changed is None or rel in changed_set or other in changed_set):
                    add(rel, "clone", size)
                    counts["21"] += 1
                    cloned = True
                    break
                seen_windows.setdefault(key, rel)
            if cloned:
                break

    for name, rel in exports.items():
        if changed is not None and rel not in changed_set:
            continue
        if not any(name in body and path != rel for path, body in texts.items()):
            add(rel, "unused-export")

    for migration in sorted((root / "migrations").glob("*.sql")) if (root / "migrations").is_dir() else []:
        undo = root / "undo" / f"UNDO_{migration.name}"
        if not undo.is_file():
            add(_rel(root, migration), "missing-undo")
            counts["35"] += 1
        lines = migration.read_text().splitlines()
        if lines and lines[0].startswith("-- generated-by: studio-policy"):
            continue
        for index, line in enumerate(lines):
            if "create policy" not in line.lower():
                continue
            previous = lines[index - 1] if index else ""
            if not previous.startswith("-- policy-exception:"):
                add(_rel(root, migration), "hand-policy")

    journey_file = root / "journeys.json"
    if journey_file.is_file():
        names = [row["name"] for row in json.loads(journey_file.read_text())]
        tests = "\n".join(path.read_text(errors="replace") for path in files(root) if "test" in path.name)
        missing = [name for name in names if name not in tests]
        counts["41"] = len(missing)
        for name in missing:
            add("journeys.json", f"journey-{name}")

    return {"errors": errors, "warnings": warnings, "counts": counts, "violations": violations}
