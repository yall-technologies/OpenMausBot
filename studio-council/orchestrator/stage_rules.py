"""Five council stages. No vote, no model names, no count of who agrees."""

LENS = {
    "A": "Architecture and Pragmatist",
    "B": "Systems, Edge Cases and 360-degree Ripple",
    "C": "Adversarial Red-Team, Security and Compliance",
}
POINT = "Build the case, break it, and speak for the person on the receiving end."
FORBIDDEN = ("deepseek", "glm", "kimi", "minimax", "qwen", "flash", "how many", "2-to-1", "two to one")


def stage_prompt(seat: str, stage: str) -> str:
    return f"Stage {stage}. {LENS[seat]}. {POINT}"


def call_count(objections: bool, stop_right: bool) -> int:
    if objections or stop_right:
        return 11
    return 8


def blind_packet(drafts: dict[str, str]) -> dict[str, str]:
    labels = ("X", "Y")
    packed = {}
    for seat, other in (("A", ("B", "C")), ("B", ("A", "C")), ("C", ("A", "B"))):
        packed[seat] = {labels[i]: drafts[name] for i, name in enumerate(other)}
    return packed


def verdict(first: dict[str, str], revised: dict[str, str], objections: list[dict]) -> dict:
    kept = []
    flagged = []
    for item in objections:
        if item.get("check_passed"):
            continue
        if not item.get("refuted"):
            kept.append(item["point"])
    for seat, earlier in first.items():
        later = revised.get(seat, earlier)
        if later != earlier and not any(item.get("evidence") and item.get("seat") == seat for item in objections):
            flagged.append(seat)
            revised[seat] = earlier
    if any(item.get("lone_evidence") for item in objections):
        chosen = next(item["point"] for item in objections if item.get("lone_evidence"))
    elif any(item.get("right_first") for item in objections):
        chosen = next(item["first"] for item in objections if item.get("right_first"))
    elif kept:
        chosen = kept[0]
    else:
        chosen = revised.get("A", "")
    return {"putt": chosen, "kept": kept, "flagged": flagged, "stages": ["0", "1", "2", "3", "4"]}


def send_back(reply: str, kept: list[str]) -> dict:
    missing = [point for point in kept if point not in reply]
    if not missing:
        return {"send_back": False}
    return {"send_back": True, "once": True, "missing": missing}
