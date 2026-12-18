"""OpenAI-compatible front for the council. OpenMausBot calls this with the openai-compat engine."""

import json
from orchestrator.bot_route import council_models
from orchestrator.cloud_seats import HANDS_MODEL, OLLAMA_CHAT_URL, cloud_models
from orchestrator.council_turn import calls, execute

MISSING_KEY = "OLLAMA_API_KEY is not set"


def models_payload() -> dict:
    ids = council_models() + cloud_models() + [HANDS_MODEL]
    seen = []
    for model_id in ids:
        if model_id not in seen:
            seen.append(model_id)
    return {"object": "list", "data": [{"id": model_id, "object": "model"} for model_id in seen]}


def chat_completion(body: dict, *, key_present: bool, complete) -> tuple[int, dict]:
    model = str(body.get("model") or "")
    if model.startswith("council-"):
        if model not in council_models():
            return 404, {"error": f"unknown council model {model}"}
        if not key_present:
            return 503, {"error": MISSING_KEY}
        text = execute(calls(False), complete)
        return 200, _message(model, text)
    if model in cloud_models():
        if not key_present:
            return 503, {"error": MISSING_KEY}
        text = complete(model, "hands")
        if not str(text).strip():
            return 502, {"error": "empty cloud reply"}
        return 200, _message(model, text)
    return 404, {"error": f"unknown model {model}"}


def ollama_complete(model: str, stage: str, *, key: str, post) -> str:
    response = post(
        OLLAMA_CHAT_URL,
        {
            "model": model,
            "messages": [{"role": "user", "content": stage}],
            "stream": False,
        },
        key,
    )
    content = response["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError("cloud reply content is not text")
    return content


def _message(model: str, text: str) -> dict:
    return {
        "id": "council-turn",
        "object": "chat.completion",
        "model": model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
    }


def encode(status: int, payload: dict) -> tuple[int, bytes]:
    return status, json.dumps(payload).encode()
