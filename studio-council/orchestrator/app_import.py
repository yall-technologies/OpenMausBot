"""One job: refuse a database import that is not withApp."""

ALLOWED = ("withApp", "with_app")


def check(source: str) -> None:
    for line in source.splitlines():
        stripped = line.strip()
        if not stripped.startswith("import") and "require(" not in stripped:
            continue
        if any(name in stripped for name in ALLOWED):
            continue
        if "db" in stripped or "database" in stripped or "createClient" in stripped:
            raise ValueError("a database import under an app must go through withApp")
