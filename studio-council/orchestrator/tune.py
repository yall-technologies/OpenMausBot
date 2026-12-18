"""Pin a trailing cell. Nothing turns the router off."""


def tune(router_rate: float, best_rate: float, best_model: str, recovered: bool) -> dict:
    if recovered:
        return {"pinned": None, "explore": "1/10"}
    if best_rate - router_rate > 3:
        return {"pinned": best_model, "explore": "1/5"}
    return {"pinned": None, "explore": "1/10"}


def router_can_be_disabled() -> bool:
    return False
