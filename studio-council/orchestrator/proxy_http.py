"""OpenAI-compatible front. One council request fans out to four keyed APIs."""

import json
import threading
import time

from orchestrator.bot_route import council_models
from orchestrator.cloud_seats import KEY_ENV, cloud_models, key_for_model, missing_model_keys, url_for_model
from orchestrator.council.grounding import conversation, ground
from orchestrator.council.pipeline import Turn
from orchestrator.db.ids import new_id
from orchestrator.hands_gate import load_config
from orchestrator.upstream import UpstreamError, reply_text

MISSING_KEYS = "each cloud seat needs its own API key"
OUTPUT = load_config()["output"]


def models_payload() -> dict:
    ids = []
    for model_id in council_models() + cloud_models():
        if model_id not in ids:
            ids.append(model_id)
    return {"object": "list", "data": [{"id": model_id, "object": "model"} for model_id in ids]}


def refusal(body: dict, env: dict[str, str]) -> tuple[int, dict] | None:
    model = str(body.get("model") or "")
    if model.startswith("council-"):
        if model not in council_models():
            return 404, {"error": f"unknown council model {model}"}
        missing = missing_model_keys(env)
        if missing:
            return 503, {"error": MISSING_KEYS, "missing": missing}
    elif model in cloud_models():
        if not key_for_model(model, env, hands=True):
            return 503, {"error": MISSING_KEYS, "missing": [KEY_ENV[model]]}
    else:
        return 404, {"error": f"unknown model {model}"}
    try:
        conversation(body.get("messages"))
    except ValueError as exc:
        return 400, {"error": str(exc)}
    return None


def chat_completion(body: dict, *, env: dict[str, str], complete, store=None, thread_id: str | None = None, progress=None) -> tuple[int, dict]:
    refused = refusal(body, env)
    if refused:
        return refused
    model = str(body["model"])
    turn_id = new_id()
    if not model.startswith("council-"):
        text = complete({"stage": "hands", "seat": "hands", "model": model, "messages": body["messages"], "request": body}, env, True)
        if not str(text).strip():
            return 502, {"error": "empty cloud reply"}
        return 200, _message(turn_id, model, text, [{"seat": "hands", "stage": "hands", "model": model, "text": text}])
    council = model.removeprefix("council-")
    messages = conversation(body["messages"])
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    lock = threading.Lock()

    def ask(call: dict) -> str:
        reply = complete({**call, "turn_id": turn_id}, env, False)
        text, used = (reply, {}) if isinstance(reply, str) else reply
        prompt, completion = int(used.get("prompt_tokens") or 0), int(used.get("completion_tokens") or 0)
        with lock:
            usage["prompt_tokens"] += prompt
            usage["completion_tokens"] += completion
        if store:
            store.called(turn_id, prompt, completion)
        if not text.strip():
            raise UpstreamError(502, f"empty reply from {call['seat']}")
        return text

    def moved(stage: str, name: str) -> None:
        if store:
            store.stage(turn_id, int(stage))
        if progress:
            progress(f"Stage {stage}: {name}\n")

    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if store:
        store.start(turn_id, council, thread_id, now)
    try:
        grounding = store.ground(council, messages, turn_id, now) if store else ground(None, council, messages, turn_id, now)
        record = (lambda row: store.record(turn_id, row)) if store else None
        result = Turn(council, messages, grounding, ask, record=record, progress=moved).run()
    except Exception as exc:
        if store:
            store.fail(turn_id, exc)
        raise
    if store:
        store.finish(turn_id, council, grounding["pack_id"], result)
    answer = result["answer"]
    wanted = (body.get("response_format") or {}).get("type") if isinstance(body.get("response_format"), dict) else None
    if wanted in ("json_object", "json_schema") and result["verdict"] is not None:
        answer = json.dumps(result["verdict"], ensure_ascii=False)
    records = [{key: row[key] for key in ("seat", "stage", "model", "text", "valid")} for row in result["records"]]
    payload = _message(turn_id, model, answer, records)
    payload["usage"] = {**usage, "total_tokens": usage["prompt_tokens"] + usage["completion_tokens"]}
    return 200, payload


def ollama_complete(call: dict, env: dict[str, str], hands: bool, *, post) -> tuple[str, dict]:
    if call["seat"] == "grounding":
        raise ValueError("grounding is local and is not an Ollama Cloud call")
    model = call["model"]
    key = key_for_model(model, env, hands=hands)
    if hands:
        request = {**call["request"], "stream": False}
        request.pop("stream_options", None)
        response = post(url_for_model(model, env), request, key)
        return reply_text(response)[0], response.get("usage") or {}
    stage = call["stage"]
    limit = OUTPUT["cross_check"] if stage == "2" else OUTPUT["chairman"] if stage == "4" else OUTPUT["draft"]
    request = {"model": model, "messages": call["messages"], "stream": False, "max_tokens": limit}
    if stage == "4":
        request["temperature"] = OUTPUT["chairman_temperature"]
    response = post(url_for_model(model, env), request, key)
    text, finish = reply_text(response)
    usage = dict(response.get("usage") or {})
    if finish == "length":
        # Reasoning models spend max_tokens on thinking, so a cut reply gets one larger budget.
        larger = max(OUTPUT["chairman_top_up"], limit * 2)
        response = post(url_for_model(model, env), {**request, "max_tokens": larger}, key)
        text, _finish = reply_text(response)
        for name in ("prompt_tokens", "completion_tokens"):
            usage[name] = int(usage.get(name) or 0) + int((response.get("usage") or {}).get(name) or 0)
    return text, usage


def _message(turn_id: str, model: str, text: str, records: list[dict]) -> dict:
    return {
        "id": f"chatcmpl-{turn_id}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "council_calls": records,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
    }


def encode(status: int, payload: dict) -> tuple[int, bytes]:
    return status, json.dumps(payload).encode()
