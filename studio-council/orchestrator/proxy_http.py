"""OpenAI-compatible front. One council request fans out to four keyed APIs."""

import json
from orchestrator.bot_route import council_models
from orchestrator.cloud_seats import KEY_ENV, cloud_models, key_for_model, missing_model_keys, url_for_model
from orchestrator.council_turn import calls, execute

MISSING_KEYS = "each cloud seat needs its own API key"


def models_payload() -> dict:
    ids = []
    for model_id in council_models() + cloud_models():
        if model_id not in ids:
            ids.append(model_id)
    return {"object": "list", "data": [{"id": model_id, "object": "model"} for model_id in ids]}


def chat_completion(body: dict, *, env: dict[str, str], complete) -> tuple[int, dict]:
    model = str(body.get("model") or "")
    if model.startswith("council-"):
        if model not in council_models():
            return 404, {"error": f"unknown council model {model}"}
        council = model.removeprefix("council-")
        missing = missing_model_keys(env)
        if missing:
            return 503, {"error": MISSING_KEYS, "missing": missing}
        verdict, records = execute(calls(council, False), lambda call: _complete_call(call, env, complete, hands=False))
        return 200, _message(model, verdict, records)
    if model in cloud_models():
        if not key_for_model(model, env, hands=True):
            return 503, {"error": MISSING_KEYS, "missing": [KEY_ENV[model]]}
        text = complete({"stage": "hands", "seat": "hands", "model": model}, env, True)
        if not str(text).strip():
            return 502, {"error": "empty cloud reply"}
        return 200, _message(model, text, [{"seat": "hands", "stage": "hands", "model": model, "text": text}])
    return 404, {"error": f"unknown model {model}"}


def _complete_call(call: dict, env: dict[str, str], complete, *, hands: bool) -> str:
    if call["seat"] == "grounding":
        return complete(call, env, False)
    return complete(call, env, hands)


def ollama_complete(call: dict, env: dict[str, str], hands: bool, *, post) -> str:
    if call["seat"] == "grounding":
        raise ValueError("grounding is local and is not an Ollama Cloud call")
    model = call["model"]
    response = post(
        url_for_model(model, env),
        {"model": model, "messages": [{"role": "user", "content": call["stage"]}], "stream": False},
        key_for_model(model, env, hands=hands),
    )
    content = response["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError("cloud reply content is not text")
    return content


def _message(model: str, text: str, records: list[dict]) -> dict:
    return {
        "id": "council-turn",
        "object": "chat.completion",
        "model": model,
        "council_calls": records,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
    }


def encode(status: int, payload: dict) -> tuple[int, bytes]:
    return status, json.dumps(payload).encode()
