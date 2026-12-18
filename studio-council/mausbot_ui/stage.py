"""Stage indicator for one live item."""


def show(item: dict) -> dict:
    return {"widget": "stage", "item": item["id"], "stage": item.get("stage", "building")}
