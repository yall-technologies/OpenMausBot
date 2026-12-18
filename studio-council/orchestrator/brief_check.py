"""Refuse a brief that breaks B4.2."""

import re
from pathlib import Path

from orchestrator.brief_roles import ROLES
from orchestrator.brief_text import consecutive_match
from orchestrator.guardrails import find_defect

FIELDS = (
    "role",
    "goal",
    "why",
    "context",
    "constraints",
    "out_of_scope",
    "output_format",
    "acceptance",
    "questions",
    "expert_frame",
)

BUSINESS = ("audience", "price", "paid", "free", "customer", "promise", "who ", "users", "barn")
TECHNICAL = ("column", "schema", "migration", "function", "table", "api", "css", "endpoint", "reorder_level")


class BriefError(ValueError):
    """The compiler refused this brief."""


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9']+", text))


def context_paths(context) -> list[str]:
    if isinstance(context, list):
        found = []
        for item in context:
            if isinstance(item, dict) and item.get("path"):
                found.append(item["path"])
            else:
                found.extend(context_paths(str(item)))
        return found
    return re.findall(r"[A-Za-z0-9_./()-]*\/[A-Za-z0-9_./()-]+", str(context))


def _same_sentence(why: str, owner_text: str) -> bool:
    left = " ".join(why.lower().split())
    right = " ".join(owner_text.lower().split())
    return bool(right) and (right in left or left == right)


def _output_ok(output_format: str, schemas: Path) -> bool:
    named = re.findall(r"[A-Za-z0-9_.-]+\.schema\.json", output_format)
    if named:
        return all((schemas / name).is_file() for name in named)
    return "/" in output_format or output_format.endswith(".json") or output_format.endswith(".md")


def _checkable(item: str) -> bool:
    text = str(item).strip()
    return len(text.split()) >= 3


def _question(item: dict) -> None:
    if not isinstance(item, dict):
        raise BriefError("question shape")
    whom = str(item.get("ask_whom", ""))
    text = str(item.get("text", ""))
    if not whom or "default" not in item or not text:
        raise BriefError("question fields")
    if whom == "owner":
        lowered = text.lower()
        if any(token in lowered for token in TECHNICAL) and not any(token in lowered for token in BUSINESS):
            raise BriefError("owner only for business choices")
        if not any(token in lowered for token in BUSINESS):
            raise BriefError("owner only for business choices")
    elif whom != "andy" and not whom.startswith("council:") and whom != "research":
        raise BriefError("ask_whom")


def check_brief(brief: dict, owner_text: str, worktree: Path, schemas: Path) -> None:
    for field in FIELDS:
        value = brief.get(field)
        if value is None or value == "" or value == []:
            raise BriefError(f"empty field {field}")
    if brief["role"] not in ROLES and brief["role"] != "hands":
        raise BriefError("role is not one of the 16")
    if word_count(str(brief["goal"])) > 40 or "and also" in str(brief["goal"]).lower():
        raise BriefError("goal")
    if not str(brief["constraints"]).strip():
        raise BriefError("constraints")
    if not str(brief["out_of_scope"]).strip():
        raise BriefError("out_of_scope")
    if _same_sentence(str(brief["why"]), owner_text):
        raise BriefError("why")
    for rel in context_paths(brief["context"]):
        if not (worktree / rel).exists():
            raise BriefError(f"missing path {rel}")
    if not _output_ok(str(brief["output_format"]), schemas):
        raise BriefError("output_format")
    items = brief["acceptance"]
    if not isinstance(items, list) or len(items) < 3 or any(not _checkable(item) for item in items):
        raise BriefError("acceptance")
    if not isinstance(brief["questions"], list):
        raise BriefError("questions")
    for item in brief["questions"]:
        _question(item)
    lines = [line for line in str(brief["expert_frame"]).splitlines() if line.strip()]
    if not 1 <= len(lines) <= 3:
        raise BriefError("expert_frame")
    blob = " ".join(str(brief[field]) for field in FIELDS)
    if consecutive_match(owner_text, blob) > 12:
        raise BriefError("The brief repeats the owner's words. Restate it.")
    defect = find_defect(blob)
    if defect:
        raise BriefError(f"guardrail: {defect}")
