"""The words each council stage is sent and the shape it must return."""

import json
import re

from orchestrator.council.stage_prompt import stage_prompt
from orchestrator.council_call import SCHEMAS
from orchestrator.stage_rules import POINT

MODEL_NAMES = re.compile(r"\b(deepseek|kimi|minimax|glm|qwen)[\w.:-]*", re.IGNORECASE)

SHAPES = {
    "1": ("lens.schema.json", {"claims": ["one claim"], "evidence": ["where it comes from"], "position": "the whole answer", "confidence": 0.7}),
    "2": ("stress.schema.json", {"objections": [{"target": "X", "point": "what is wrong", "check": "what would settle it"}], "ranking": ["Y", "X"]}),
    "3": ("lens.schema.json", {"claims": ["one claim"], "evidence": ["where it comes from"], "position": "the revised answer", "confidence": 0.7,
                               "refuted": [{"point": "an objection", "evidence": "why it does not hold"}]}),
    "4": ("chairman.schema.json", {"ruling": "the council's answer to the user", "reasons": ["why"], "dissent": ["an objection nobody refuted"]}),
}

TASKS = {
    "1": f"Answer the user's latest message in full, then add what your lens sees. {POINT} Put the whole answer in position.",
    "2": "Stress-test the two anonymous drafts X and Y. List each real flaw with the check that would settle it. "
         "Use an empty objections list when neither draft has a real flaw. Rank the two drafts best first.",
    "3": "Revise your own draft only where an objection names a flaw. Change a position only for new evidence. "
         "List each objection you refute with its evidence; leave the rest standing.",
    "4": "Write the council's one answer to the user's latest message in ruling. Rule on the evidence, never on how many drafts agree. "
         "Add no claim the drafts and the grounding do not support. Keep every unrefuted objection in dissent. "
         "If the user's ask is wrong, say no, say why, and give the corrected recommendation.",
}


def schema_for(stage: str) -> dict:
    return json.loads((SCHEMAS / SHAPES[stage][0]).read_text())


def anonymous(text: str) -> str:
    return MODEL_NAMES.sub("[model]", text)


def prompt(call: dict, council: str, card: str, material: str) -> str:
    stage = call["stage"]
    return stage_prompt(
        call["seat"], stage, council=council, owner_card=card, material=material, task=TASKS[stage],
        schema=json.dumps(schema_for(stage)), example=json.dumps(SHAPES[stage][1]), model=call["model"],
    )


def extract_json(text: str) -> str:
    body = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", body, flags=re.DOTALL)
    if fenced and fenced.group(1).strip().startswith("{"):
        body = fenced.group(1).strip()
    start = body.find("{")
    if start < 0:
        return body
    try:
        value, _end = json.JSONDecoder().raw_decode(body[start:])
    except json.JSONDecodeError:
        return body
    return json.dumps(value)


def as_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(as_text(item) for item in value)
    if isinstance(value, dict):
        return "; ".join(f"{key}: {as_text(item)}" for key, item in value.items())
    return str(value)


def render_verdict(verdict: dict) -> str:
    parts = [as_text(verdict.get("ruling")).strip()]
    for key, title in (("reasons", "Why"), ("dissent", "Open objections")):
        items = verdict.get(key) or []
        if not isinstance(items, list):
            items = [items]
        lines = [f"- {as_text(item).strip()}" for item in items if as_text(item).strip()]
        if lines:
            parts.append(f"**{title}**\n" + "\n".join(lines))
    return "\n\n".join(part for part in parts if part)
