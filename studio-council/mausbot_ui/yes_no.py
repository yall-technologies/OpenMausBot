"""One-tap yes or no for one live item."""


def show(item: dict) -> dict:
    return {"widget": "yes_no", "item": item["id"], "prompt": item.get("prompt", "Ship this")}
