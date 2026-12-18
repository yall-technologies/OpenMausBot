"""One council reply is the five-stage turn. A single cloud model cannot answer a council bot."""

from orchestrator.cloud_seats import GROUNDING_MODEL, SEATS, cloud_models


def calls(objections: bool) -> list[dict]:
    planned = [{"stage": "0", "seat": "grounding", "model": GROUNDING_MODEL}]
    for seat in ("A", "B", "C"):
        planned.append({"stage": "1", "seat": seat, "model": SEATS[seat]})
    for seat in ("A", "B", "C"):
        planned.append({"stage": "2", "seat": seat, "model": SEATS[seat]})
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


def execute(planned: list[dict], complete) -> str:
    require_four_cloud_models(planned)
    verdict = ""
    for call in planned:
        verdict = complete(call["model"], call["stage"])
    if not isinstance(verdict, str) or not verdict.strip():
        raise ValueError("chairman returned an empty verdict")
    return verdict
