"""The @design brief carries screenshots, the catalog, use numbers, and three findings."""

RANK = {"Broken": 0, "Wrong": 1, "Polish": 2, "OK": 3}


def brief(screens: list[dict], catalog: list[str], findings: list[dict]) -> dict:
    described = [{"shot": row["shot"], "words": row["note"], "uses": row["uses"]} for row in screens]
    worst = sorted(findings, key=lambda row: (RANK[row["severity"]], row["shot"]))[:3]
    return {"screenshots": described, "catalog": list(catalog), "worst": worst}
