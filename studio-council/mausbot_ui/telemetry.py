"""Telemetry pill for one live item."""


def show(item: dict) -> dict:
    return {"widget": "telemetry", "item": item["id"], "value": item.get("value", "clear")}
