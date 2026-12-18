"""Stage indicator rendered through show_widget, pin_widget, and show_html."""


def show_widget(item: dict) -> dict:
    return {"name": "stage", "item": item["id"], "stage": item.get("stage", "building")}


def pin_widget(item: dict) -> dict:
    return {"name": "stage", "item": item["id"], "pinned": True}


def show_html(item: dict) -> str:
    stage = item.get("stage", "building")
    return (
        f'<section data-widget="stage" data-item="{item["id"]}">'
        f'<p>Stage {stage}</p>'
        f'<button type="button" data-action="open" data-item="{item["id"]}">Open</button>'
        f"</section>"
    )


def show(item: dict) -> dict:
    return {"widget": "stage", "card": show_widget(item), "pin": pin_widget(item), "html": show_html(item)}
