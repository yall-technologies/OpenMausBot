"""A lens under the bar is not seated. Hands and chair stay apart."""

from orchestrator.cloud_seats import MODELS, chair_model, hands_model


def seat_lenses(scores: dict[str, float], bar: float) -> list[str]:
    return [model for model in MODELS if scores.get(model, 0) >= bar and model != chair_model("ceo")]


def accept(chair: str, hands: str) -> None:
    if chair == hands:
        raise ValueError("hands and chair are the same model")


def starting_hands(council: str = "ceo") -> str:
    return hands_model(council)
