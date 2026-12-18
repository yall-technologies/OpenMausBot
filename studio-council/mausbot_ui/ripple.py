"""Ripple drawer rendered through show_widget, pin_widget, and show_html."""


def show_widget(item: dict) -> dict:
    return {"name": "ripple", "item": item["id"], "effects": list(item.get("effects") or [])}


def pin_widget(item: dict) -> dict:
    return {"name": "ripple", "item": item["id"], "pinned": True}


def show_html(item: dict) -> str:
    effects = "".join(f"<li>{name}</li>" for name in item.get("effects") or [])
    return (
        f'<section data-widget="ripple" data-item="{item["id"]}">'
        f"<ul>{effects}</ul>"
        f'<button type="button" data-action="open" data-item="{item["id"]}">Open</button>'
        f"</section>"
    )


def show(item: dict) -> dict:
    return {"widget": "ripple", "card": show_widget(item), "pin": pin_widget(item), "html": show_html(item)}
