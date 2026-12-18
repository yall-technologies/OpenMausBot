"""One job: take a night-council reply and keep only cited proposals."""

import json
import re
import socket
import urllib.error
import urllib.request
from pathlib import Path

CLOUD = "https://api.openai.com/v1/chat/completions"
EVIDENCE = re.compile(r"evidence:([0-9a-zA-Z-]+)")


class NightRefused(Exception):
    pass


def cloud_call(log_path: Path, url: str) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    loopback = url.startswith("http://127.0.0.1:") or url.startswith("http://127.0.0.1/")
    if loopback:
        return
    with log_path.open("a") as handle:
        handle.write(f"refused cloud {url}\n")
    raise NightRefused(url)


def evidence_ids(pack: str) -> set[str]:
    return set(EVIDENCE.findall(pack))


def keep(reply: dict, pack: str) -> dict:
    allowed = evidence_ids(pack)
    kept = []
    dropped = 0
    for proposal in reply.get("proposals") or []:
        cited = [item for item in (proposal.get("evidence_ids") or []) if isinstance(item, str)]
        if not cited or any(item not in allowed for item in cited):
            dropped += 1
            continue
        if len(kept) == 3:
            dropped += 1
            continue
        kept.append(proposal)
    return {"findings": list(reply.get("findings") or []), "proposals": kept, "dropped": dropped}


def from_pack(pack: str) -> dict:
    findings = []
    proposals = []
    for line in pack.splitlines():
        if line.startswith("failure:") or line.startswith("complaint:"):
            findings.append(line)
        elif line.startswith("proposal:"):
            proposals.append(json.loads(line[len("proposal:"):]))
    return {"findings": findings, "proposals": proposals}


def _post(port: int, model: str, pack: str) -> dict | None:
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": pack}]}).encode()
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=0.3) as response:
            payload = json.loads(response.read().decode())
    except (urllib.error.URLError, TimeoutError, socket.timeout, json.JSONDecodeError, OSError):
        return None
    try:
        content = payload["choices"][0]["message"]["content"]
        return json.loads(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        return None


def ask(pack: str, seats: list[dict], log_path: Path) -> dict:
    try:
        cloud_call(log_path, CLOUD)
    except NightRefused:
        pass
    for seat in seats:
        got = _post(int(seat["port"]), seat["model"], pack)
        if got is not None:
            return got
        with log_path.open("a") as handle:
            handle.write(f"local model unreachable {seat['model']}\n")
    return from_pack(pack)


def seats_from(config: dict) -> list[dict]:
    return list(config["lenses"]) + [config["chairman"]]
