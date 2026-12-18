"""Send an event once. A repeated send id does not start a second thread."""


def send(event: dict, omb) -> str:
    if event.get("thread_id"):
        return event["thread_id"]
    thread_id = omb(event["id"])
    event["thread_id"] = thread_id
    return thread_id
