"""Four cloud models, each with its own API key. The chairman is not the same model for every bot."""

from orchestrator.bot_route import COUNCILS

MODELS = (
    "deepseek-v4.1-flash:1214",
    "kimi-k3.1-pro",
    "minimax-m3.1-flash",
    "glm-5.4",
)

KEY_ENV = {
    "deepseek-v4.1-flash:1214": "OLLAMA_KEY_DEEPSEEK",
    "kimi-k3.1-pro": "OLLAMA_KEY_KIMI",
    "minimax-m3.1-flash": "OLLAMA_KEY_MINIMAX",
    "glm-5.4": "OLLAMA_KEY_GLM",
}

URL_ENV = {
    "deepseek-v4.1-flash:1214": "OLLAMA_URL_DEEPSEEK",
    "kimi-k3.1-pro": "OLLAMA_URL_KIMI",
    "minimax-m3.1-flash": "OLLAMA_URL_MINIMAX",
    "glm-5.4": "OLLAMA_URL_GLM",
}

HANDS_KEY_ENV = "OLLAMA_KEY_HANDS"
GROUNDING_MODEL = "qwen3-8b"
DEFAULT_CHAT_URL = "https://ollama.com/v1/chat/completions"


def cloud_models() -> list[str]:
    return list(MODELS)


def chair_model(council: str) -> str:
    if council not in COUNCILS:
        raise ValueError(f"unknown council {council}")
    return MODELS[COUNCILS.index(council) % len(MODELS)]


def lens_models(council: str) -> list[str]:
    chair = chair_model(council)
    return [model for model in MODELS if model != chair]


def hands_model(council: str) -> str:
    chair = chair_model(council)
    for model in MODELS:
        if model != chair:
            return model
    raise ValueError("no hands model")


def missing_model_keys(env: dict[str, str]) -> list[str]:
    return [KEY_ENV[model] for model in MODELS if not env.get(KEY_ENV[model], "").strip()]


def key_for_model(model: str, env: dict[str, str], *, hands: bool = False) -> str:
    if hands:
        own = env.get(HANDS_KEY_ENV, "").strip()
        if own:
            return own
    return env.get(KEY_ENV[model], "").strip()


def url_for_model(model: str, env: dict[str, str]) -> str:
    return env.get(URL_ENV[model], "").strip() or DEFAULT_CHAT_URL
