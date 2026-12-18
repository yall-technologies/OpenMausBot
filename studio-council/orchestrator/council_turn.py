"""One council reply is four separate model calls, then the chairman's combined verdict."""

from orchestrator.cloud_seats import GROUNDING_MODEL, SEATS, cloud_models


def calls(objections: bool) -> list[dict]:
    planned = [{"stage": "0", "seat": "grounding", "model": GROUNDING_MODEL}]
    for stage in ("1", "2"):
        for seat in ("A", "B", "C"):
            planned.append({"stage": stage, "seat": seat, "model": SEATS[seat]})
    if objections:
        for seat in ("A", "B", "C"):
            planned.append({"stage": "3", "seat": seat, "model": SEATS[seat]})
    planned.append({"stage": "4", "seat": "chair", "model": SEATS["chair"]})
    require_four_cloud_models(planned)
    return planned


def require_four_cloud_models(planned: list[dict]) -> None:
    used = {call["model"] for call in planned if call["seat"] != "grounding"}
    if used != set(cloud_models()):
        raise ValueError("a council turn needs the four cloud seats")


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
