"""Flag a bake-off task every arm passes, and count Owner turns after start."""


def flag_swap(passes: list[bool]) -> bool:
    return bool(passes) and all(passes)


def owner_touches(turns: list[dict]) -> int:
    return sum(1 for turn in turns if turn.get("who") == "owner" and turn.get("after_start"))
