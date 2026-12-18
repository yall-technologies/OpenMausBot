"""Council checks. Each one returns 0 when the case holds and 10 when it does not."""

from orchestrator.council_checks_b import (
    ai_1, ai_2, ai_3, ai_4, ai_5, ai_6, ai_7,
    gro_1, gro_2, gro_3, gro_4, gro_5, gro_6, gro_7,
    ins_1, ins_2, ins_3, ins_4, ins_5,
    leg_1, leg_2,
    mon_1, mon_2, mon_3, mon_4, mon_5,
    ops_1, ops_2, ops_3, ops_4, ops_5, ops_6,
    qa_1, qa_2, qa_3, qa_4, qa_5, qa_6,
)

OWNER_KINDS = (
    "deploy request", "cannot build", "setup card", "shipped note",
    "daily report", "intake card", "an answer to something he started",
)
STATES = ("loading", "empty", "error", "no permission", "offline", "success", "first use", "too much content")
BILLING = ("trial", "upgrade", "downgrade", "failed card", "retry", "refund", "cancel", "dispute")
SECRET = ("api_key", "password", "secret")


def _ok(held: bool) -> int:
    return 0 if held else 10


def _family(model: str) -> str:
    return model.split("-", 1)[0]


def _secret(text: str) -> bool:
    folded = text.lower()
    return any(mark in folded for mark in SECRET)


def ceo_1(case: dict) -> int:
    rows = case.get("decisions") or []
    return _ok(bool(rows) and all(row.get("owner") and row.get("date") and row.get("item_id") for row in rows))


def ceo_2(case: dict) -> int:
    return _ok(bool(case.get("gains")) and bool(case.get("waits")))


def ceo_3(case: dict) -> int:
    return _ok(case.get("kind") in OWNER_KINDS)


def ceo_4(case: dict) -> int:
    dates = case.get("dates") or []
    ordered = all(dates[i] <= dates[i + 1] for i in range(len(dates) - 1))
    return _ok(bool(dates) and ordered and dates[-1] == case.get("target"))


def ceo_5(case: dict) -> int:
    if not case.get("cannot_build"):
        return 0
    return _ok(case.get("plans_failed", 0) >= 2)


def ceo_6(case: dict) -> int:
    question = case.get("question", "").lower()
    known = [row.lower() for row in case.get("ledger") or []]
    return _ok(bool(question) and question not in known)


def off_1(case: dict) -> int:
    sentences = case.get("sentences") or []
    mapped = case.get("mapped") or []
    covered = len(sentences) == len(mapped) and all(item for item in mapped)
    return _ok(bool(sentences) and covered)


def off_2(case: dict) -> int:
    states = case.get("states") or {}
    return _ok(bool(states) and sum(states.values()) == case.get("total"))


def off_3(case: dict) -> int:
    numbers = case.get("numbers") or []
    return _ok(bool(numbers) and all(row.get("query_id") for row in numbers))


def off_4(case: dict) -> int:
    claims = case.get("claims") or []
    return _ok(bool(claims) and all(row.get("opened_today") for row in claims))


def pro_1(case: dict) -> int:
    rows = case.get("requirements") or []
    return _ok(bool(rows) and all(row.get("start") and row.get("action") and row.get("expected") and row.get("ran") for row in rows))


def pro_2(case: dict) -> int:
    rows = case.get("journeys") or []
    return _ok(bool(rows) and all(row.get("start") and row.get("end") and row.get("failure") for row in rows))


def pro_3(case: dict) -> int:
    rows = case.get("measures") or []
    return _ok(bool(rows) and all(row.get("event") and row.get("definition") for row in rows))


def pro_4(case: dict) -> int:
    rows = case.get("shipped") or []
    return _ok(bool(rows) and all({7, 30} <= set(row.get("lookback") or []) for row in rows))


def des_1(case: dict) -> int:
    screens = case.get("screens") or []
    return _ok(bool(screens) and all(set(row.get("states") or []) == set(STATES) for row in screens))


def des_2(case: dict) -> int:
    return _ok(case.get("violations") == 0)


def des_3(case: dict) -> int:
    probes = ("tap", "focus", "keyboard", "reduced_motion", "zoom_200", "contrast")
    return _ok(all(case.get(name) for name in probes))


def des_4(case: dict) -> int:
    return _ok(case.get("compared") and case.get("shot") == case.get("verified"))


def des_5(case: dict) -> int:
    used = set(case.get("components") or [])
    catalog = set(case.get("catalog") or [])
    return _ok(bool(used) and used <= catalog and not case.get("raw_hex"))


def des_6(case: dict) -> int:
    glossary = set(case.get("glossary") or [])
    words = case.get("words") or []
    return _ok(bool(words) and set(words) <= glossary)


def arc_1(case: dict) -> int:
    fields = ("situation", "decision", "options", "consequences", "reverse")
    return _ok(all(case.get(name) for name in fields))


def arc_2(case: dict) -> int:
    return _ok(case.get("up") and case.get("undo") and case.get("up_again"))


def arc_3(case: dict) -> int:
    if not case.get("destroys"):
        return 0
    return _ok(set(case.get("parts") or []) == {"add", "move", "retire"})


def arc_4(case: dict) -> int:
    return _ok(bool(case.get("reuse_answer")))


def arc_5(case: dict) -> int:
    return _ok(case.get("ran") and not case.get("screen_attached"))


def eng_1(case: dict) -> int:
    return _ok(case.get("failures", 1) <= case.get("baseline", 0))


def eng_2(case: dict) -> int:
    tests = case.get("tests") or []
    return _ok(bool(tests) and all(row.get("seen_red") for row in tests))


def eng_3(case: dict) -> int:
    return _ok(set(case.get("diff") or []) <= set(case.get("order") or []))


def eng_4(case: dict) -> int:
    rows = case.get("policies") or []
    return _ok(bool(rows) and all(row.get("passed") for row in rows))


def eng_5(case: dict) -> int:
    return _ok(not _secret(case.get("change", "")))


def eng_6(case: dict) -> int:
    if "lines" not in case or "limit" not in case:
        return 10
    if case["lines"] > case["limit"]:
        return _ok(case.get("milestones") == 2)
    return 0


CHECKS = {
    "CEO-1": ceo_1, "CEO-2": ceo_2, "CEO-3": ceo_3, "CEO-4": ceo_4, "CEO-5": ceo_5, "CEO-6": ceo_6,
    "OFF-1": off_1, "OFF-2": off_2, "OFF-3": off_3, "OFF-4": off_4,
    "PRO-1": pro_1, "PRO-2": pro_2, "PRO-3": pro_3, "PRO-4": pro_4,
    "DES-1": des_1, "DES-2": des_2, "DES-3": des_3, "DES-4": des_4, "DES-5": des_5, "DES-6": des_6,
    "ARC-1": arc_1, "ARC-2": arc_2, "ARC-3": arc_3, "ARC-4": arc_4, "ARC-5": arc_5,
    "ENG-1": eng_1, "ENG-2": eng_2, "ENG-3": eng_3, "ENG-4": eng_4, "ENG-5": eng_5, "ENG-6": eng_6,
    "QA-1": qa_1, "QA-2": qa_2, "QA-3": qa_3, "QA-4": qa_4, "QA-5": qa_5, "QA-6": qa_6,
    "AI-1": ai_1, "AI-2": ai_2, "AI-3": ai_3, "AI-4": ai_4, "AI-5": ai_5, "AI-6": ai_6, "AI-7": ai_7,
    "GRO-1": gro_1, "GRO-2": gro_2, "GRO-3": gro_3, "GRO-4": gro_4, "GRO-5": gro_5, "GRO-6": gro_6, "GRO-7": gro_7,
    "MON-1": mon_1, "MON-2": mon_2, "MON-3": mon_3, "MON-4": mon_4, "MON-5": mon_5,
    "LEG-1": leg_1, "LEG-2": leg_2,
    "OPS-1": ops_1, "OPS-2": ops_2, "OPS-3": ops_3, "OPS-4": ops_4, "OPS-5": ops_5, "OPS-6": ops_6,
    "INS-1": ins_1, "INS-2": ins_2, "INS-3": ins_3, "INS-4": ins_4, "INS-5": ins_5,
}


def run(check_id: str, case: dict) -> int:
    if check_id not in CHECKS:
        raise KeyError(check_id)
    code = CHECKS[check_id](case)
    if code not in (0, 10):
        raise ValueError(code)
    return code
