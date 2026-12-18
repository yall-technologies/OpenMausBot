"""Swap bulky entries for references before any summary is written."""


def shrink(entries: list[dict], used: int, window: int, store: dict) -> dict:
    if window <= 0:
        raise ValueError("window")
    if used / window < 0.6:
        return {"entries": entries, "summary": None}
    swapped = []
    for entry in entries:
        if entry.get("bulky"):
            store[entry["id"]] = entry["body"]
            swapped.append({"ref": entry["id"]})
        else:
            swapped.append(entry)
    return {"entries": swapped, "summary": "shrunk after the references were written"}


def reread(ref: str, store: dict) -> str:
    return store[ref]
