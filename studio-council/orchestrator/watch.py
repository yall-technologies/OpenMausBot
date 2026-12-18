"""One job: act on an abuse report and raise an alert after a burst of failed sign-ins."""

from orchestrator.db import watch_io

BURST = 5


def sign_in_failed(conn, account: str, at: str) -> bool:
    count = watch_io.failure_count(conn, account) + 1
    watch_io.add_failure(conn, f"{account}-{count}", account, at)
    if count == BURST:
        watch_io.add_alert(conn, f"burst-{account}", "signin", account, at)
        return True
    return False


def abuse(conn, report_id: str, target: str, body: str) -> str:
    if not target or not body:
        raise ValueError("an abuse report needs a target and a body")
    watch_io.open_report(conn, report_id, target, body)
    return watch_io.report_state(conn, report_id)[1]


def appeal(conn, report_id: str, text: str) -> None:
    watch_io.appeal(conn, report_id, text)
