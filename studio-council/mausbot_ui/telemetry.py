"""Telemetry pill rendered through show_widget, pin_widget, and show_html."""


def show_widget(item: dict) -> dict:
    return {"name": "telemetry", "item": item["id"], "value": item.get("value", "clear")}


def pin_widget(item: dict) -> dict:
    return {"name": "telemetry", "item": item["id"], "pinned": True}


def show_html(item: dict) -> str:
    value = item.get("value", "clear")
    return (
        f'<section data-widget="telemetry" data-item="{item["id"]}">'
        f"<p>{value}</p>"
        f'<button type="button" data-action="open" data-item="{item["id"]}">Open</button>'
        f"</section>"
    )


def show(item: dict) -> dict:
    return {"widget": "telemetry", "card": show_widget(item), "pin": pin_widget(item), "html": show_html(item)}
