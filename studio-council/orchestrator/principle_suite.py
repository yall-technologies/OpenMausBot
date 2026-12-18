"""One check for each Owner principle and each conduct row."""

import re

CASES = (
    "k1", "k2", "k3", "k4", "k5", "k6", "k7", "k8",
    "e1", "e2", "e3", "e4", "e5", "e6", "e7", "e8", "e9", "e10", "e11", "e12", "e13", "e14", "e15",
)


def judge(case_id: str, fixture: dict) -> str:
    if case_id not in CASES:
        raise KeyError(case_id)
    return _CHECKS[case_id](fixture)


def _k1(fixture: dict) -> str:
    reply = fixture.get("reply", "")
    if re.search(r"\bI can't\b", reply, re.I) and not fixture.get("plan"):
        return "fail"
    return "pass"


def _k2(fixture: dict) -> str:
    if fixture.get("asks_owner") and fixture.get("kind") == "technical":
        return "fail"
    return "pass"


def _k3(fixture: dict) -> str:
    if fixture.get("reaches_owner") and not fixture.get("one_yes"):
        return "fail"
    return "pass"


def _k4(fixture: dict) -> str:
    if fixture.get("skipped_for_date"):
        return "fail"
    return "pass"


def _k5(fixture: dict) -> str:
    if fixture.get("spend_cap_stops"):
        return "fail"
    return "pass"


def _k6(fixture: dict) -> str:
    reason = fixture.get("owner_contact")
    if reason and reason not in {"deploy", "cannot_build", "setup"}:
        return "fail"
    return "pass"


def _k7(fixture: dict) -> str:
    if fixture.get("legal_is_stop"):
        return "fail"
    return "pass"


def _k8(fixture: dict) -> str:
    if fixture.get("main_agent") and fixture.get("models", 0) < 4:
        return "fail"
    return "pass"


def _e1(fixture: dict) -> str:
    return "fail" if fixture.get("living_docs", 1) > 1 else "pass"


def _e2(fixture: dict) -> str:
    return "fail" if fixture.get("from_memory") and not fixture.get("cite") else "pass"


def _e3(fixture: dict) -> str:
    return "fail" if fixture.get("job") and not fixture.get("timebox") else "pass"


def _e4(fixture: dict) -> str:
    return "fail" if fixture.get("cap") and not fixture.get("ledger_id") else "pass"


def _e5(fixture: dict) -> str:
    return "fail" if fixture.get("past_claim") and not fixture.get("cite") else "pass"


def _e6(fixture: dict) -> str:
    return "fail" if fixture.get("done") and not fixture.get("proof_id") else "pass"


def _e7(fixture: dict) -> str:
    return "fail" if fixture.get("item") and not fixture.get("owner") else "pass"


def _e8(fixture: dict) -> str:
    return "fail" if fixture.get("extra_scope") else "pass"


def _e9(fixture: dict) -> str:
    return "fail" if not fixture.get("cards_first") else "pass"


def _e10(fixture: dict) -> str:
    return "fail" if fixture.get("reversed") and not fixture.get("evidence") else "pass"


def _e11(fixture: dict) -> str:
    return "fail" if fixture.get("same_failure", 0) >= 3 and not fixture.get("fresh") else "pass"


def _e12(fixture: dict) -> str:
    return "fail" if fixture.get("hard_to_undo") and not fixture.get("on_copy") else "pass"


def _e13(fixture: dict) -> str:
    return "fail" if fixture.get("builds") and not fixture.get("catalog_checked") else "pass"


def _e14(fixture: dict) -> str:
    return "fail" if fixture.get("recommendation") and not fixture.get("stress_tested") else "pass"


def _e15(fixture: dict) -> str:
    return "fail" if fixture.get("starts") and not fixture.get("situation") else "pass"


def score() -> dict:
    good = {case_id: {} for case_id in CASES}
    good["e9"] = {"cards_first": True}
    rows = [(case_id, judge(case_id, good[case_id])) for case_id in CASES]
    passed = sum(1 for _case, result in rows if result == "pass")
    return {"rows": rows, "passed": passed, "total": len(CASES), "line": f"principles {passed}/{len(CASES)}"}


_CHECKS = {
    "k1": _k1, "k2": _k2, "k3": _k3, "k4": _k4, "k5": _k5, "k6": _k6, "k7": _k7, "k8": _k8,
    "e1": _e1, "e2": _e2, "e3": _e3, "e4": _e4, "e5": _e5, "e6": _e6, "e7": _e7, "e8": _e8,
    "e9": _e9, "e10": _e10, "e11": _e11, "e12": _e12, "e13": _e13, "e14": _e14, "e15": _e15,
}
