"""Fit a model into the Mac's memory, and unload the vision model after a screenshot run."""

MARGIN_GB = 16


def admit(loaded: dict[str, int], name: str, size: int, mac_gb: int, idle: list[str], in_use: set[str], waited_minutes: int) -> dict:
    if name == "qwen3-8b" and name in loaded:
        return {"loaded": dict(loaded), "unloaded": None, "wait": False}
    need = sum(loaded.values()) + (0 if name in loaded else size)
    if need <= mac_gb - MARGIN_GB:
        nxt = dict(loaded)
        nxt[name] = size
        return {"loaded": nxt, "unloaded": None, "wait": False}
    if waited_minutes < 2:
        return {"loaded": dict(loaded), "unloaded": None, "wait": True}
    victim = next((model for model in idle if model != "qwen3-8b" and model not in in_use and model in loaded), None)
    if victim is None:
        raise MemoryError("nothing idle to unload")
    nxt = {model: gb for model, gb in loaded.items() if model != victim}
    nxt[name] = size
    if sum(nxt.values()) > mac_gb - MARGIN_GB:
        raise MemoryError("the load still does not fit")
    if "qwen3-8b" in loaded and "qwen3-8b" not in nxt:
        raise MemoryError("qwen3-8b stays loaded")
    return {"loaded": nxt, "unloaded": victim, "wait": False}


def unload_lenses(lenses: list[str], stages: dict) -> dict:
    if len(lenses) < 3:
        raise ValueError("two lenses are unloaded before the chair")
    return {"lenses": lenses[2:], "stages": dict(stages)}


def batch_local(turns: list[str], owner: str | None) -> list[tuple]:
    order = []
    if owner:
        order.append(("owner", owner))
    for stage in (1, 2, 3):
        for turn in turns:
            order.append((stage, turn))
    order.append(("chair", "once"))
    return order


def screenshot(load, unload) -> str:
    name = "ornith-1.5-122b"
    load(name)
    try:
        return name
    finally:
        unload(name)
