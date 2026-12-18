"""Fail a build that repeats a defect class caught in review."""

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path

from orchestrator.team_shape import parse_team

COUNCILS = (
    "ceo", "office", "product", "design", "architect", "engineering", "qa-release",
    "ai-council", "growth", "money", "legal-safety", "ops-support", "inspector",
)
HANDS = ("eng-exec", "qa-exec", "ops-exec")
BOTS = COUNCILS + HANDS
REQUIRED_SECTIONS = ("who you are", "scope/boundaries", "what you return", "hard refusals")
HAND_MARKS = {
    "eng-exec": ("work order", "engineering jail"),
    "qa-exec": ("auditor jail", "measuring"),
    "ops-exec": ("work order names", "engineering jail"),
}
_MARK = (
    "TO" + "DO",
    "FIX" + "ME",
    "Not" + "Implemented" + "Error",
    "place" + "holder",
    "stu" + "b",
)
_SQL = (
    "CRE" + "ATE TABLE",
    "INS" + "ERT INTO",
    "SEL" + "ECT ",
    "UPD" + "ATE ",
    "DEL" + "ETE FROM",
)
_FIXTURES = ("lorem " + "ipsum", "demo " + "user", "fixture-" + "user", "hardcoded " + "fixture")
_NO_OPS = {"true", "echo ok", "orchestrator.checks ok"}


@dataclass(frozen=True)
class Violation:
    code: str
    path: str
    detail: str


def scan(root: Path) -> list[Violation]:
    root = Path(root)
    found: list[Violation] = []
    found.extend(_thin(root))
    found.extend(_team(root))
    found.extend(_souls(root))
    found.extend(_no_ops(root))
    found.extend(_ui(root))
    found.extend(_sql(root))
    return found


def _rel(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _thin(root: Path) -> list[Violation]:
    found = []
    for folder in ("orchestrator", "bin"):
        base = root / folder
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.suffix not in {".py", ".sh", ""} and path.name != "omb":
                continue
            text = path.read_text(errors="ignore")
            for token in _MARK:
                if re.search(rf"\b{re.escape(token)}\b", text):
                    found.append(Violation("thin-shell", _rel(root, path), token))
            if path.suffix == ".py" and _pass_only(text):
                found.append(Violation("thin-shell", _rel(root, path), "pass-only"))
    return found


def _pass_only(text: str) -> bool:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if functions:
        return all(_empty_body(node.body) for node in functions)
    body = [node for node in tree.body if not _doc(node)]
    return len(body) == 1 and isinstance(body[0], ast.Pass)


def _doc(node: ast.AST) -> bool:
    return isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant) and isinstance(node.value.value, str)


def _empty_body(stmts: list[ast.stmt]) -> bool:
    real = [stmt for stmt in stmts if not _doc(stmt)]
    if not real:
        return True
    if len(real) == 1 and isinstance(real[0], ast.Pass):
        return True
    return len(real) == 1 and isinstance(real[0], ast.Expr) and isinstance(real[0].value, ast.Constant) and real[0].value.value is Ellipsis


def _team(root: Path) -> list[Violation]:
    path = root / "control" / "studio-team.yaml"
    if not path.is_file():
        return [Violation("team-schema", "control/studio-team.yaml", "missing")]
    try:
        data = parse_team(path.read_text())
    except ValueError as exc:
        return [Violation("team-schema", "control/studio-team.yaml", str(exc))]
    problems = []
    if str(data.get("version")) != "1":
        problems.append("version")
    teams = data.get("teams")
    if not isinstance(teams, list) or not teams or not all(isinstance(team, dict) and team.get("name") for team in teams):
        problems.append("teams")
    bots = data.get("bots")
    if not isinstance(bots, list):
        problems.append("bots")
        bots = []
    by_name = {bot.get("name"): bot for bot in bots if isinstance(bot, dict)}
    if len(bots) != len(BOTS) or set(by_name) != set(BOTS):
        problems.append("16 bots")
    for name in BOTS:
        bot = by_name.get(name)
        if not isinstance(bot, dict):
            continue
        problems.extend(_bot_problems(name, bot, root))
    if not isinstance(data.get("rooms"), list) or not data.get("rooms"):
        problems.append("rooms")
    if not isinstance(data.get("routines"), list) or not data.get("routines"):
        problems.append("routines")
    return [Violation("team-schema", "control/studio-team.yaml", ", ".join(problems))] if problems else []


def _bot_problems(name: str, bot: dict, root: Path) -> list[str]:
    missing = [field for field in ("approval", "model", "tools") if field not in bot]
    tools = bot.get("tools")
    if not isinstance(tools, dict) or "allow" not in tools or "deny" not in tools:
        missing.append(f"{name} tools")
    model = str(bot.get("model") or "")
    hands = name in HANDS
    if hands:
        if bot.get("approval") != "full" or bot.get("computer") != "local" or not str(bot.get("cwd") or "").startswith("/"):
            missing.append(name)
        prefix = "studio-hands/" if name == "eng-exec" else "studio-audit/"
        if not model.startswith(prefix):
            missing.append(f"{name} model")
    else:
        if bot.get("approval") != "ask" or bot.get("computer") != "off" or "cwd" in bot:
            missing.append(name)
        if model != f"studio-council/council-{name}":
            missing.append(f"{name} model")
        if bool(bot.get("chief")) != (name == "ceo"):
            missing.append(f"{name} chief")
    soul = bot.get("soul")
    soul_file = soul.get("file") if isinstance(soul, dict) else None
    if not soul_file or not (root / "control" / soul_file).is_file():
        missing.append(f"{name} soul")
    return missing


def _souls(root: Path) -> list[Violation]:
    folder = root / "control" / "souls"
    if not folder.is_dir():
        return [Violation("soul-boilerplate", "control/souls", "missing")]
    texts = {path.name: path.read_text() for path in sorted(folder.glob("*.md"))}
    found = []
    for name in HANDS:
        file_name = f"{name}.md"
        text = texts.get(file_name, "").lower()
        if any(mark not in text for mark in HAND_MARKS[name]):
            found.append(Violation("soul-boilerplate", f"control/souls/{file_name}", "hands role"))
    sentences: dict[str, set[str]] = {}
    for name, text in texts.items():
        lowered = text.lower()
        if any(section not in lowered for section in REQUIRED_SECTIONS) or _meaningful_lines(text) < 15:
            found.append(Violation("soul-boilerplate", f"control/souls/{name}", "short or missing sections"))
        parts = {" ".join(part.lower().split()) for part in re.split(r"[.\n]", text) if len(part.split()) >= 8}
        sentences[name] = parts
    seen: dict[str, str] = {}
    for name, parts in sentences.items():
        for part in parts:
            if part in seen and seen[part] != name:
                found.append(Violation("soul-boilerplate", f"control/souls/{name}", "shared line"))
                break
            seen[part] = name
    return found


def _meaningful_lines(text: str) -> int:
    count = 0
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and len(stripped.split()) >= 4:
            count += 1
    return count


def _no_ops(root: Path) -> list[Violation]:
    found = []
    for name in ("loops.json", "gates.json"):
        path = root / "control" / name
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            found.append(Violation("noop-check", f"control/{name}", str(exc)))
            continue
        for command in _strings(payload):
            if _noop(command):
                found.append(Violation("noop-check", f"control/{name}", command))
    return found


def _strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [item for child in value.values() for item in _strings(child)]
    if isinstance(value, list):
        return [item for child in value for item in _strings(child)]
    return []


def _noop(command: str) -> bool:
    folded = " ".join(command.strip().lower().split())
    return folded in _NO_OPS or folded.startswith("echo ok")


def _ui(root: Path) -> list[Violation]:
    folder = root / "ui"
    if not folder.is_dir():
        return []
    found = []
    for path in folder.rglob("*"):
        if path.suffix not in {".html", ".js"} or not path.is_file():
            continue
        text = path.read_text(errors="ignore").lower()
        if any(phrase in text for phrase in _FIXTURES):
            found.append(Violation("fixture-ui", _rel(root, path), "hardcoded fixture text"))
    return found


def _sql(root: Path) -> list[Violation]:
    found = []
    for folder in ("orchestrator", "bin"):
        base = root / folder
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or "/db/" in f"/{path.as_posix()}/" or "__pycache__" in path.parts:
                continue
            text = path.read_text(errors="ignore")
            if any(marker in text for marker in _SQL):
                found.append(Violation("sql-outside-db", _rel(root, path), "raw sql"))
    return found


