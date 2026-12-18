"""One council reply is four separate model calls. The chairman model depends on the bot."""

from orchestrator.cloud_seats import GROUNDING_MODEL, chair_model, cloud_models, lens_models


def calls(council: str, objections: bool) -> list[dict]:
    lenses = lens_models(council)
    planned = [{"stage": "0", "seat": "grounding", "model": GROUNDING_MODEL}]
    for stage in ("1", "2"):
        for seat, model in zip(("A", "B", "C"), lenses):
            planned.append({"stage": stage, "seat": seat, "model": model})
    if objections:
        for seat, model in zip(("A", "B", "C"), lenses):
            planned.append({"stage": "3", "seat": seat, "model": model})
    planned.append({"stage": "4", "seat": "chair", "model": chair_model(council)})
    require_four_cloud_models(planned)
    return planned


def inspector_calls() -> list[dict]:
    return [
        {"stage": "0", "seat": "grounding", "model": GROUNDING_MODEL},
        {"stage": "1", "seat": "evidence", "model": "record"},
        {"stage": "2", "seat": "check", "model": "record"},
        {"stage": "3", "seat": "verdict", "model": "inspector"},
    ]


def require_four_cloud_models(planned: list[dict]) -> None:
    used = {call["model"] for call in planned if call["seat"] != "grounding"}
    if used != set(cloud_models()):
        raise ValueError("a council turn needs the four cloud models")


def execute(planned: list[dict], complete) -> tuple[str, list[dict]]:
    require_four_cloud_models(planned)
    records = []
    verdict = ""
    for call in planned:
        text = complete(call)
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"empty reply from {call['seat']}")
        records.append({"seat": call["seat"], "stage": call["stage"], "model": call["model"], "text": text})
        verdict = text
    return verdict, records
