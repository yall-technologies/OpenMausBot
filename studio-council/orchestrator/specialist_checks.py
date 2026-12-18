"""The 27 run-side specialists. Live and armed checks return 0 or 10."""

RUN = (
    ("N-01", "live"), ("N-02", "live"), ("N-03", "live"), ("N-04", "live"),
    ("N-05", "later"), ("N-06", "later"), ("N-07", "live"), ("N-08", "later"),
    ("N-09", "later"), ("N-10", "live"), ("N-11", "later"), ("N-12", "later"),
    ("N-13", "armed"), ("N-14", "armed"), ("N-15", "live"), ("N-16", "later"),
    ("N-17", "later"), ("N-18", "live"), ("N-19", "later"), ("N-20", "later"),
    ("N-21", "later"), ("N-22", "armed"), ("N-23", "later"), ("N-24", "later"),
    ("N-25", "later"), ("N-26", "later"), ("N-27", "later"),
)


def _ok(held: bool) -> int:
    return 0 if held else 10


def counts() -> dict[str, int]:
    found = {"live": 0, "armed": 0, "later": 0}
    for _name, state in RUN:
        found[state] += 1
    return found


def n01(case: dict) -> int:
    reports = case.get("reports") or []
    bugs = case.get("bugs") or []
    aged = all(row.get("age_hours", 99) <= 24 or row.get("owner") for row in reports)
    steps = bool(bugs) and all(row.get("steps") and row.get("seen_failing") for row in bugs)
    return _ok(bool(reports) and aged and steps)


def n02(case: dict) -> int:
    return _ok(case.get("seen_minutes", 99) <= 5 and bool(case.get("incident_id")))


def n03(case: dict) -> int:
    rows = case.get("probe_rows") or []
    promise = case.get("worked", 0) / len(rows) if rows else 0
    return _ok(len(rows) >= 1 and promise >= 0.99 and case.get("double_failure_alert") and case.get("jump_alert"))


def n04(case: dict) -> int:
    if not case.get("closed"):
        return 0
    return _ok(bool(case.get("write_up")) and bool(case.get("new_check")))


def n07(case: dict) -> int:
    weak = case.get("weaknesses") or []
    return _ok(all(row.get("severity") != "high" or row.get("age_days", 0) <= 14 for row in weak))


def n10(case: dict) -> int:
    keys = case.get("keys") or []
    return _ok(bool(keys) and all(row.get("id") and row.get("days_left", 0) >= 14 for row in keys))


def n13(case: dict) -> int:
    return _ok(bool(case.get("acted")) and bool(case.get("appeal")))


def n14(case: dict) -> int:
    return _ok(bool(case.get("processed")) and bool(case.get("counter_notice")))


def n15(case: dict) -> int:
    records = all(case.get(name) for name in ("spf", "dkim", "dmarc"))
    inboxes = case.get("inboxes") or []
    return _ok(records and len(inboxes) >= 3 and all(inboxes))


def n18(case: dict) -> int:
    limit = case.get("limit_pct", 0)
    alert = case.get("alert_before_80")
    table = bool(case.get("weekly_table"))
    if limit < 80:
        return _ok(table)
    return _ok(alert and table)


def n22(case: dict) -> int:
    journeys = case.get("journeys") or []
    articles = set(case.get("articles") or [])
    shipped = case.get("shipped") or []
    noted = all(row.get("release_note") for row in shipped)
    return _ok(bool(journeys) and set(journeys) <= articles and noted)


CHECKS = {
    "N-01": n01, "N-02": n02, "N-03": n03, "N-04": n04, "N-07": n07, "N-10": n10,
    "N-13": n13, "N-14": n14, "N-15": n15, "N-18": n18, "N-22": n22,
}


def run(check_id: str, case: dict) -> int:
    code = CHECKS[check_id](case)
    if code not in (0, 10):
        raise ValueError(code)
    return code
