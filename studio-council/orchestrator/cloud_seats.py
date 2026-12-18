"""Ollama Cloud seats for one council turn. Local grounding is not a cloud seat."""

SEATS = {
    "A": "deepseek-v4.1-flash",
    "B": "glm-5.4",
    "C": "minimax-m3.1-flash",
    "chair": "kimi-k3.1-pro",
}

HANDS_MODEL = "deepseek-v4.1-flash"
GROUNDING_MODEL = "qwen3-8b"
OLLAMA_CHAT_URL = "https://ollama.com/v1/chat/completions"


def cloud_models() -> list[str]:
    return [SEATS["A"], SEATS["B"], SEATS["C"], SEATS["chair"]]


def hands_differs_from_chair() -> None:
    if HANDS_MODEL == SEATS["chair"]:
        raise ValueError("hands model and chairman model must be different")
