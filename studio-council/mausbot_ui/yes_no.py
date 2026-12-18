"""Yes or no card bound to the shared Mission Control answer store."""


def show_widget(item: dict) -> dict:
    return {
        "name": "yes_no",
        "item": item["id"],
        "actions": [
            {"name": "yes", "store": "widget_answers"},
            {"name": "no", "store": "widget_answers"},
        ],
    }


def pin_widget(item: dict) -> dict:
    return {"name": "yes_no", "item": item["id"], "pinned": True}


def show_html(item: dict) -> str:
    item_id = item["id"]
    return (
        f'<form data-widget="yes_no" data-item="{item_id}" data-store="widget_answers">'
        f'<button type="button" data-action="yes" data-item="{item_id}">Yes</button>'
        f'<button type="button" data-action="no" data-item="{item_id}">No</button>'
        f"</form>"
    )


def show(item: dict) -> dict:
    return {"widget": "yes_no", "card": show_widget(item), "pin": pin_widget(item), "html": show_html(item)}
