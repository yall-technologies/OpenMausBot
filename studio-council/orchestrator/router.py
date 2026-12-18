"""Hands candidates for a council. The chairman model is never one of them."""

from orchestrator.cloud_seats import MODELS, chair_model


def hands_candidates(council: str) -> list[str]:
    chair = chair_model(council)
    return [model for model in MODELS if model != chair]
