"""The share of a 28-day allowance a probe set has used."""


def used_share(probes: list[dict], allowance: int) -> float:
    if allowance <= 0:
        raise ValueError("allowance")
    bad = sum(1 for probe in probes if not probe["ok"])
    return bad / allowance


def spent(share: float) -> bool:
    return share >= 1
