"""Later council checks. Each one returns 0 or 10."""

BILLING = ("trial", "upgrade", "downgrade", "failed card", "retry", "refund", "cancel", "dispute")
SECRET = ("api_key", "password", "secret")


def _ok(held: bool) -> int:
    return 0 if held else 10


def _family(model: str) -> str:
    return model.split("-", 1)[0]


def _secret(text: str) -> bool:
    folded = text.lower()
    return any(mark in folded for mark in SECRET)


def qa_1(case: dict) -> int:
    journeys = case.get("journeys") or []
    tested = set(case.get("tested") or [])
    return _ok(bool(journeys) and set(journeys) <= tested)


def qa_2(case: dict) -> int:
    return _ok(_family(case.get("tests_model", "")) != _family(case.get("code_model", "same")))


def qa_3(case: dict) -> int:
    return _ok(bool(case.get("mutant_killed")))


def qa_4(case: dict) -> int:
    return _ok(bool(case.get("rehearsal_id")))


def qa_5(case: dict) -> int:
    return _ok(bool(case.get("alert_id")))


def qa_6(case: dict) -> int:
    names = ("lead_time", "deploys", "recovery", "fail_share", "rework_share")
    return _ok(all(name in case for name in names) and "target" not in case)


def ai_1(case: dict) -> int:
    return _ok(bool(case.get("eval_id")) and case.get("after", -1) >= case.get("before", 0))


def ai_2(case: dict) -> int:
    digest = case.get("held_out")
    return _ok(bool(digest) and digest == case.get("recorded") and digest not in case.get("prompt", ""))


def ai_3(case: dict) -> int:
    rows = case.get("injections") or []
    return _ok(bool(rows) and all(row.get("passed") for row in rows))


def ai_4(case: dict) -> int:
    return _ok(not case.get("executed") and not case.get("unescaped") and not case.get("as_sql"))


def ai_5(case: dict) -> int:
    return _ok(not _secret(case.get("soul", "")) and not _secret(case.get("brief", "")))


def ai_6(case: dict) -> int:
    return _ok(case.get("live_tools") == case.get("file_tools") and bool(case.get("file_tools")))


def ai_7(case: dict) -> int:
    return _ok("tokens" in case and "cap" not in case)


def gro_1(case: dict) -> int:
    rows = case.get("claims") or []
    return _ok(bool(rows) and all(row.get("feature") and row.get("state") in {"shipped", "planned"} for row in rows))


def gro_2(case: dict) -> int:
    links = case.get("links") or []
    return _ok(bool(links) and all(row.get("status") == 200 for row in links))


def gro_3(case: dict) -> int:
    return _ok(all(case.get(name) for name in ("spf", "dkim", "dmarc", "unsubscribe_header", "unsubscribe_link")))


def gro_4(case: dict) -> int:
    landed = case.get("inboxes") or []
    return _ok(len(landed) >= 3 and all(landed))


def gro_5(case: dict) -> int:
    if not case.get("read"):
        return 10
    return _ok(case.get("rate", 1) < 0.003 or case.get("flagged"))


def gro_6(case: dict) -> int:
    sends = case.get("sends") or []
    return _ok(bool(sends) and all(row.get("source") for row in sends))


def gro_7(case: dict) -> int:
    leads = case.get("leads") or []
    return _ok(bool(leads) and all(row.get("next_action") for row in leads))


def mon_1(case: dict) -> int:
    return _ok(set(case.get("events") or []) == set(BILLING))


def mon_2(case: dict) -> int:
    tx = case.get("transactions", 0)
    payout = case.get("payout")
    bank = case.get("bank")
    end = case.get("start", 0) + case.get("activity", 0) - (payout or 0)
    return _ok(tx == payout == bank and end == case.get("ending"))


def mon_3(case: dict) -> int:
    return _ok(case.get("first") == case.get("second") and case.get("event") == case.get("again"))


def mon_4(case: dict) -> int:
    margin = case.get("price", 0) - case.get("cost", 0)
    return _ok(margin > 0 or case.get("flagged"))


def mon_5(case: dict) -> int:
    rows = case.get("numbers") or []
    return _ok(bool(rows) and all(row.get("tx_id") for row in rows))


def leg_1(case: dict) -> int:
    columns = set(case.get("columns") or [])
    classified = set(case.get("classified") or [])
    return _ok(bool(columns) and columns <= classified)


def leg_2(case: dict) -> int:
    tables = case.get("tables") or []
    return _ok(bool(tables) and all(row.get("rls") and row.get("policy_passed") for row in tables))


def ops_1(case: dict) -> int:
    return _ok(bool(case.get("cite")))


def ops_2(case: dict) -> int:
    return _ok(bool(case.get("steps")) and case.get("seen_failing"))


def ops_3(case: dict) -> int:
    rows = case.get("reports") or []
    fresh = all(row.get("age_hours", 99) <= 24 or row.get("owner") for row in rows)
    return _ok(bool(rows) and fresh)


def ops_4(case: dict) -> int:
    keys = case.get("keys") or []
    return _ok(bool(keys) and all(row.get("id") and row.get("days_left", 0) >= 14 for row in keys))


def ops_5(case: dict) -> int:
    return _ok(bool(case.get("restore_ok")))


def ops_6(case: dict) -> int:
    return _ok(bool(case.get("spare_passed")))


def ins_1(case: dict) -> int:
    return _ok(_family(case.get("inspector", "")) != _family(case.get("worker", "same")))


def ins_2(case: dict) -> int:
    cited = set(case.get("cited") or [])
    existing = set(case.get("existing") or [])
    return _ok(bool(cited) and cited <= existing)


def ins_3(case: dict) -> int:
    if not case.get("rejected"):
        return 0
    return _ok(bool(case.get("failing_check")))


def ins_4(case: dict) -> int:
    return _ok(case.get("sample_from") == "daemon" and bool(case.get("seed")))


def ins_5(case: dict) -> int:
    return _ok(case.get("rerun") == case.get("claimed") and case.get("claimed") is not None)
