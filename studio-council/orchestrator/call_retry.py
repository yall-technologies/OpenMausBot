"""Retry a failed call three times. The third try repeats the validator error."""


def attempt(work) -> dict:
    error = None
    seen = []
    for number in range(1, 4):
        payload = {"try": number, "error": error, "wait": (number * 17) % 50}
        seen.append(payload)
        try:
            result = work(payload)
        except ValueError as exc:
            error = str(exc)
            continue
        return {"ok": True, "result": result, "tries": seen}
    return {"ok": False, "tries": seen, "error": error}
