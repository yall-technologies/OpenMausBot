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
SHARED_KEY_ENV = "OLLAMA_API_KEY"
SHARED_KEY_SWITCH = "STUDIO_SHARED_OLLAMA_KEY"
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


def shared_key(env: dict[str, str]) -> str:
    if env.get(SHARED_KEY_SWITCH, "").strip() != "1":
        return ""
    return env.get(SHARED_KEY_ENV, "").strip()


def missing_model_keys(env: dict[str, str]) -> list[str]:
    return [KEY_ENV[model] for model in MODELS if not key_for_model(model, env)]


def key_for_model(model: str, env: dict[str, str], *, hands: bool = False) -> str:
    if hands:
        own = env.get(HANDS_KEY_ENV, "").strip()
        if own:
            return own
    return env.get(KEY_ENV[model], "").strip() or shared_key(env)


def key_source(model: str, env: dict[str, str]) -> str:
    if env.get(KEY_ENV[model], "").strip():
        return KEY_ENV[model]
    return SHARED_KEY_ENV if shared_key(env) else ""


def secret_values(env: dict[str, str]) -> list[str]:
    names = (*KEY_ENV.values(), HANDS_KEY_ENV, SHARED_KEY_ENV, "STUDIO_PROXY_KEY")
    return [value for name in names if (value := env.get(name, "").strip())]


def url_for_model(model: str, env: dict[str, str]) -> str:
    return env.get(URL_ENV[model], "").strip() or DEFAULT_CHAT_URL
