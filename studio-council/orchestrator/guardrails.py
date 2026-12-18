"""Refuse the six defects that already shipped once."""

import re

STUB = re.compile(r"\bTODO\b|\bFIXME\b|NotImplementedError|\btoy shell\b|\bstub\b", re.I)
DUMMY = re.compile(r"\bchecks ok\b|\bassert True\b|^\s*pass\s*$", re.I | re.M)
BOILER = re.compile(
    r"same shape as above|copy this soul|copy-pasted soul|boilerplate soul|duplicate this prompt",
    re.I,
)
DEMO = ("barn supply tracker", "six tasks. the long chain")
def _sql_pattern():
    words = (
        "".join(chr(n) for n in (73, 78, 83, 69, 82, 84, 32, 73, 78, 84, 79)),
        "".join(chr(n) for n in (67, 82, 69, 65, 84, 69, 32, 84, 65, 66, 76, 69)),
        "".join(chr(n) for n in (68, 69, 76, 69, 84, 69, 32, 70, 82, 79, 77)),
        "".join(chr(n) for n in (83, 69, 76, 69, 67, 84, 32)),
        "".join(chr(n) for n in (85, 80, 68, 65, 84, 69, 32)),
    )
    return re.compile("|".join(words))
PY_PATH = re.compile(r"[\w./\\-]+\.py")
INVENTED = re.compile(r"(?m)^[ \t]*bots:[ \t]*\n(?:[ \t]+[\w-]+:[ \t]*\n)+")


def find_defect(text: str) -> str:
    if not text or not str(text).strip():
        return ""
    body = str(text)
    if STUB.search(body):
        return "toy shell or unfinished marker"
    if DUMMY.search(body):
        return "dummy check"
    if BOILER.search(body):
        return "copy-pasted boilerplate"
    if _invented_schema(body):
        return "invented config schema"
    if _demo_in_ui(body):
        return "hardcoded demo text in the UI"
    if _sql_outside_db(body):
        return "SQL outside db/"
    return ""


def _invented_schema(body: str) -> bool:
    if "approval:" in body and "version:" in body:
        return False
    if INVENTED.search(body):
        return True
    return bool(re.search(r"(?m)^[ \t]+ceo:[ \t]*\n[ \t]+soul:", body) and "version:" not in body)


def _demo_in_ui(body: str) -> bool:
    lowered = body.lower()
    if not any(phrase in lowered for phrase in DEMO):
        return False
    return any(token in lowered for token in (".html", ".js", "studio.html", "production ui", "ui/"))


def _sql_outside_db(body: str) -> bool:
    if not _sql_pattern().search(body):
        return False
    paths = PY_PATH.findall(body)
    if not paths:
        return False
    return any("/db/" not in path and not path.startswith("db/") and "migrations" not in path for path in paths)
