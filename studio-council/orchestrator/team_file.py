"""Check studio-team.yaml against the headless team-file schema."""

from pathlib import Path

import yaml

from orchestrator.paths import ROOT

TEAM_FILE = ROOT / "control" / "studio-team.yaml"
COUNCILS = (
    "ceo", "office", "product", "design", "architect", "engineering", "qa-release",
    "ai-council", "growth", "money", "legal-safety", "ops-support", "inspector",
)
HANDS = ("eng-exec", "qa-exec", "ops-exec")
BOT_FIELDS = (
    "name", "team", "title", "description", "chief", "soul", "model",
    "approval", "computer", "browser", "tools", "skills",
)
TOP_FIELDS = {"version", "teams", "bots", "rooms", "routines"}


def load(path: Path | None = None) -> dict:
    target = path or TEAM_FILE
    return yaml.safe_load(target.read_text())


def problems(doc: dict, base: Path | None = None) -> list[str]:
    found = []
    root = base or TEAM_FILE.parent
    unknown = set(doc) - TOP_FIELDS
    if unknown:
        found.append(f"unknown fields: {sorted(unknown)}")
    if doc.get("version") != 1:
        found.append("version must be 1")
    teams = doc.get("teams") or []
    if not teams or any("name" not in team for team in teams):
        found.append("teams need a name")
    team_names = {team.get("name") for team in teams}
    bots = doc.get("bots") or []
    names = [bot.get("name") for bot in bots]
    if names != list(COUNCILS) + list(HANDS):
        found.append(f"bots must be the 16 in order, got {names}")
    chiefs = [bot.get("name") for bot in bots if bot.get("chief") is True]
    if chiefs != ["ceo"]:
        found.append(f"only ceo is chief, got {chiefs}")
    for bot in bots:
        missing = [key for key in BOT_FIELDS if key not in bot]
        if missing:
            found.append(f"{bot.get('name')} missing {missing}")
            continue
        name = bot["name"]
        if bot["team"] not in team_names:
            found.append(f"{name} team is not declared")
        soul = bot["soul"]
        if not isinstance(soul, dict) or "file" not in soul:
            found.append(f"{name} soul must be a file")
        else:
            soul_path = root / soul["file"]
            if not soul_path.is_file():
                found.append(f"{name} soul file is missing")
            elif soul_path.stat().st_size >= 24000:
                found.append(f"{name} soul is over 24000 bytes")
        model = str(bot["model"])
        if model.count("/") != 1 or model.startswith("/") or model.endswith("/"):
            found.append(f"{name} model must be INSTANCE/MODEL")
        if name in COUNCILS:
            if bot["approval"] != "ask" or bot["computer"] != "off" or bot["browser"] is not False:
                found.append(f"{name} must be ask, computer off, browser false")
            if "cwd" in bot:
                found.append(f"{name} council has no cwd")
            if model != f"studio-council/council-{name}":
                found.append(f"{name} model id")
        else:
            if bot["approval"] != "full" or bot["computer"] != "local" or bot["browser"] is not False:
                found.append(f"{name} must be full, local, browser false")
            cwd = str(bot.get("cwd", ""))
            if not cwd.startswith("/") or "~" in cwd:
                found.append(f"{name} cwd must be an absolute path")
            expected = "studio-hands/default" if name == "eng-exec" else "studio-audit/default"
            if model != expected:
                found.append(f"{name} model id")
        tools = bot["tools"]
        if not isinstance(tools, dict) or "allow" not in tools or "deny" not in tools:
            found.append(f"{name} tools need allow and deny")
        elif tools["deny"] == [] or tools["deny"] is None:
            found.append(f"{name} empty deny means every tool")
        skills = bot["skills"]
        if not isinstance(skills, list) or not skills:
            found.append(f"{name} needs skills")
        else:
            for skill in skills:
                if not isinstance(skill, dict) or skill.get("enabled") is not True:
                    found.append(f"{name} skill must be enabled")
                elif not (root / skill["file"]).is_file():
                    found.append(f"{name} skill file is missing")
        if "\n" in str(bot["title"]) or len(str(bot["title"])) > 100:
            found.append(f"{name} title length")
        if "\n" in str(bot["description"]):
            found.append(f"{name} description must be one line")
    rooms = doc.get("rooms") or []
    bot_names = set(names)
    if not rooms:
        found.append("rooms are required")
    for room in rooms:
        for member in room.get("members") or []:
            if member not in bot_names:
                found.append(f"room member {member} is not a bot")
        if room.get("responder") not in bot_names and room.get("responder") not in {"everyone", "mentions"}:
            found.append("room responder")
    routines = doc.get("routines") or []
    if not routines:
        found.append("routines are required")
    for routine in routines:
        if routine.get("bot") not in bot_names:
            found.append("routine bot")
        schedule = routine.get("schedule") or {}
        if schedule.get("type") != "cron" or not schedule.get("expression") or not schedule.get("timeZone"):
            found.append("routine schedule")
        prompt = routine.get("prompt")
        if isinstance(prompt, dict) and not (root / prompt.get("file", "")).is_file():
            found.append("routine prompt file is missing")
    return found
