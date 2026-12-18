"""One function: a new id, made by the writer."""

import uuid


def new_id() -> str:
    return str(uuid.uuid4())
