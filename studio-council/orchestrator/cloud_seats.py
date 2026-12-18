"""Four cloud seats, each with its own API key. One shared key is not a seat key."""

SEATS = {
    "A": "deepseek-v4.1-flash",
    "B": "glm-5.4",
    "C": "minimax-m3.1-flash",
    "chair": "kimi-k3.1-pro",
}

SEAT_KEY_ENV = {
    "A": "OLLAMA_KEY_DEEPSEEK",
    "B": "OLLAMA_KEY_GLM",
    "C": "OLLAMA_KEY_MINIMAX",
    "chair": "OLLAMA_KEY_KIMI",
}

SEAT_URL_ENV = {
    "A": "OLLAMA_URL_DEEPSEEK",
    "B": "OLLAMA_URL_GLM",
    "C": "OLLAMA_URL_MINIMAX",
    "chair": "OLLAMA_URL_KIMI",
}

HANDS_MODEL = "deepseek-v4.1-flash"
HANDS_KEY_ENV = "OLLAMA_KEY_HANDS"
GROUNDING_MODEL = "qwen3-8b"
DEFAULT_CHAT_URL = "https://ollama.com/v1/chat/completions"


def cloud_models() -> list[str]:
    return [SEATS[seat] for seat in ("A", "B", "C", "chair")]


def hands_differs_from_chair() -> None:
    if HANDS_MODEL == SEATS["chair"]:
        raise ValueError("hands model and chairman model must be different")


def seat_of(model: str) -> str:
    for seat, name in SEATS.items():
        if name == model:
            return seat
    raise ValueError(f"unknown cloud model {model}")


def missing_seat_keys(env: dict[str, str]) -> list[str]:
    return [SEAT_KEY_ENV[seat] for seat in ("A", "B", "C", "chair") if not env.get(SEAT_KEY_ENV[seat], "").strip()]


def key_for_model(model: str, env: dict[str, str], *, hands: bool = False) -> str:
    if hands:
        own = env.get(HANDS_KEY_ENV, "").strip()
        if own:
            return own
    return env.get(SEAT_KEY_ENV[seat_of(model)], "").strip()


def url_for_model(model: str, env: dict[str, str]) -> str:
    return env.get(SEAT_URL_ENV[seat_of(model)], "").strip() or DEFAULT_CHAT_URL
