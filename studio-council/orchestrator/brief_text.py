"""Word overlap, similarity, and the rendered brief body."""

import re
from difflib import SequenceMatcher

from orchestrator.brief_roles import template_name


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def consecutive_match(owner_text: str, brief_text: str) -> int:
    """Longest run of brief words that also appears in order in the Owner text."""
    owner = words(owner_text)
    brief = words(brief_text)
    if not owner or not brief:
        return 0
    owner_windows = set()
    for size in range(1, len(owner) + 1):
        for start in range(0, len(owner) - size + 1):
            owner_windows.add(tuple(owner[start:start + size]))
    best = 0
    for start in range(len(brief)):
        for size in range(best + 1, len(brief) - start + 1):
            if tuple(brief[start:start + size]) in owner_windows:
                best = size
            else:
                break
    return best


def similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, words(left), words(right)).ratio()


def render_brief(brief: dict, template_text: str, situation: str = "", recall: str = "", owner_card: str = "") -> str:
    name = template_name(brief["role"])
    acceptance = brief["acceptance"]
    if isinstance(acceptance, list):
        acceptance = "\n".join(f"- {item}" for item in acceptance)
    questions = brief["questions"]
    if isinstance(questions, list):
        lines = []
        for item in questions:
            lines.append(f"- {item.get('text', '')} ask {item.get('ask_whom', '')} default {item.get('default', '')}")
        questions = "\n".join(lines)
    context = brief["context"]
    if isinstance(context, list):
        context = "\n".join(str(part) for part in context)
    values = {
        "role": name,
        "owner_card": owner_card.strip(),
        "goal": str(brief["goal"]),
        "why": str(brief["why"]),
        "context": str(context),
        "constraints": str(brief["constraints"]),
        "out_of_scope": str(brief["out_of_scope"]),
        "output_format": str(brief["output_format"]),
        "acceptance": str(acceptance),
        "questions": str(questions),
        "expert_frame": str(brief["expert_frame"]),
        "situation": situation,
        "recall": recall,
    }
    rendered = template_text
    for key, value in values.items():
        rendered = rendered.replace("{{" + key + "}}", value)
    if name in ("growth", "money") and "Sales and money" not in rendered:
        rendered += "\n## Sales and money\nName the chain this moves. Separate cash received from promised revenue.\n"
    return rendered if rendered.endswith("\n") else rendered + "\n"
