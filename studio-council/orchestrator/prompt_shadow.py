"""Prompt ids on call rows, and shadow scoring for templates."""

import hashlib


def call_row(prompt_id: str, prompt: str, template: str, model: str, seat: str, point_of_view: str, started_at: str) -> dict:
    return {
        "prompt_id": prompt_id,
        "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest(),
        "template_hash": hashlib.sha256(template.encode()).hexdigest(),
        "model": model,
        "seat": seat,
        "point_of_view": point_of_view,
        "started_at": started_at,
    }


def shadow_score(schema_valid_rate: float, true_objection_rate: float, would_merge: float) -> float:
    return schema_valid_rate + true_objection_rate + would_merge


def shadow_outcome(live: dict, candidate: dict) -> dict:
    """A candidate that loses on the three scores never reaches trial."""
    live_score = shadow_score(live["schema_valid_rate"], live["true_objection_rate"], live["would_merge"])
    cand_score = shadow_score(candidate["schema_valid_rate"], candidate["true_objection_rate"], candidate["would_merge"])
    reaches = cand_score > live_score
    return {"reached_trial": reaches, "delivered": False, "score": cand_score}
