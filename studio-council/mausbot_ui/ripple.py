"""Ripple drawer for one live item."""


def show(item: dict) -> dict:
    return {"widget": "ripple", "item": item["id"], "effects": item.get("effects", [])}
