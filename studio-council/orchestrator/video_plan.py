"""One job: seat 38 signs a video plan only when it has a price or adverts."""


def sign(plan: dict, seat: int) -> None:
    if seat != 38:
        raise RuntimeError("seat 38 signs the video plan")
    if not plan.get("price") and not plan.get("adverts"):
        raise RuntimeError("a video plan needs a price or adverts")
