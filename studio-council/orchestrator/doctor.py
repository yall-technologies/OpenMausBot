"""One job: report the installed tuner, speech model, and trace exporter."""

import importlib
import importlib.metadata
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "not installed"


def _gepa() -> str:
    if _version("dspy") == "not installed":
        return "no"
    try:
        importlib.import_module("dspy.teleprompt.gepa")
    except ImportError:
        return "no"
    return "yes"


def _speech() -> str:
    path = ROOT / "control" / "voice.json"
    if not path.is_file():
        return "not installed"
    data = json.loads(path.read_text())
    model = data.get("speech_model") or data.get("model")
    return model or "not installed"


def _phoenix() -> str:
    try:
        importlib.import_module("opentelemetry.exporter.otlp.proto.http.trace_exporter")
        exporter = "otlp-http"
    except ImportError:
        exporter = "not installed"
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT") or os.environ.get("PHOENIX_COLLECTOR_URL") or "unset"
    return f"{exporter} {endpoint}"


def facts() -> dict[str, str]:
    return {"dspy": _version("dspy"), "gepa": _gepa(), "speech": _speech(), "phoenix": _phoenix()}


def report() -> str:
    return "\n".join(f"{key} {value}" for key, value in facts().items()) + "\n"
