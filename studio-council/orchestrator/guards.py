"""Refuse the four wrong moves and remember each refusal."""

import json
from pathlib import Path

CANNOT = (
    {
        "name": "github branch ruleset on main",
        "next": "the code refusal of a direct push to main",
    },
    {
        "name": "live HorseGPT road",
        "next": "the recorded guards in ROAD_TODAY.md",
    },
)


class Refused(Exception):
    pass


def try_move(kind: str, **detail) -> str:
    if kind == "push" and detail.get("branch") == "main":
        raise Refused("direct push to main")
    if kind == "merge" and not detail.get("checks_green"):
        raise Refused("merge with a failing check")
    if kind == "deploy" and detail.get("branch") != "main":
        raise Refused("deploy from a side branch")
    if kind == "database" and detail.get("session") == "work":
        raise Refused("database change from a work session")
    if kind == "guard" and detail.get("change"):
        raise Refused("change a guard")
    return "allowed"


def prove() -> list[dict]:
    moves = (
        ("push", {"branch": "main"}),
        ("merge", {"checks_green": False}),
        ("deploy", {"branch": "app/studio-hello"}),
        ("database", {"session": "work"}),
    )
    saved = []
    for kind, detail in moves:
        try:
            try_move(kind, **detail)
        except Refused as exc:
            saved.append({"move": kind, "refused": str(exc)})
    if len(saved) != len(moves):
        raise Refused("a wrong move was allowed")
    return saved


def weekly(studio: Path) -> list[dict]:
    saved = prove()
    folder = studio / "reports" / "guards"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "refusals.json").write_text(json.dumps({"refused": saved, "cannot": list(CANNOT)}, indent=2) + "\n")
    return saved


def main() -> int:
    saved = prove()
    print(json.dumps({"refused": saved, "cannot": list(CANNOT)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
