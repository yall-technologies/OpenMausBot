"""Company colours are computed. Colour is never the only signal."""


def colour(result: str | None, incident_open: bool, past_due: bool, probation: bool) -> dict:
    if result in {"broken", "missed"} or incident_open or past_due:
        signal = "broken" if result == "broken" else "missed" if result == "missed" else "incident" if incident_open else "past due"
        return {"colour": "red", "signal": signal}
    if result == "tripped" or probation:
        return {"colour": "amber", "signal": "tripped" if result == "tripped" else "probation"}
    return {"colour": "green", "signal": "clear"}
