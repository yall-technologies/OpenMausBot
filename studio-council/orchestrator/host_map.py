"""Map a mini-app host to its path and share the login cookie across hosts."""


class CookieJar:
    def __init__(self) -> None:
        self.domain = ""
        self.user = ""

    def sign_in(self, host: str, user: str) -> None:
        parts = host.split(".")
        self.domain = "." + ".".join(parts[-2:])
        self.user = user

    def signed_in(self, host: str) -> bool:
        parts = host.split(".")
        return bool(self.user) and self.domain == "." + ".".join(parts[-2:])


def rewrite(host: str, rows: list[dict]) -> dict:
    slug = host.split(".")[0]
    match = next((row for row in rows if row["slug"] == slug and row.get("subdomain")), None)
    if match is None:
        return {"status": 404, "path": None}
    return {"status": 200, "path": f"/{slug}"}
