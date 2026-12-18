"""Only N-13, N-14, and N-22 arm. A signup sets those three live."""

ARMED = ("N-13", "N-14", "N-22")


def on_signup(rows: list[dict], account_id: str) -> dict:
    updated = []
    for row in rows:
        copy = dict(row)
        if copy["id"] in ARMED:
            copy["status"] = "live"
            copy["armed_state"] = "live"
        updated.append(copy)
    others = [row["id"] for row in rows if row.get("arm") and row["id"] not in ARMED]
    return {
        "rows": updated,
        "line": f"{account_id} signed up. N-13, N-14 and N-22 are live.",
        "others": others,
    }
