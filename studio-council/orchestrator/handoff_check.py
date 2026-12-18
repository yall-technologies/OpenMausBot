"""Read a handoff back, and ask a key who it is before the loop trusts it."""

import hashlib


def send_handoff(text: str, *, write, read_back, limit: int) -> dict:
    digest = hashlib.sha256(text.encode()).hexdigest()
    record = {"body": text, "sha256": digest, "length": len(text), "as_file": len(text) > limit}
    write(record)
    got = read_back()
    whole = got.get("body") == text and got.get("sha256") == digest and got.get("length") == len(text)
    if whole:
        return {"sent": True, "as_file": record["as_file"], "sha256": digest}
    return {"sent": False, "retry": "file", "sha256": digest}


def check_keys(rows: list[dict], ask) -> dict:
    tripped = []
    for row in rows:
        heard = ask(row["id"])
        if heard != row["label"]:
            tripped.append(row["id"])
    return {"tripped": bool(tripped), "ids": tripped}
