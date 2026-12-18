"""HTTP routes for the fixture quality gate, registry, host map, and policy generator."""

from pathlib import Path


def route_phase7(studio, method: str, path: str, body: dict):
    if method == "POST" and path == "/api/quality":
        changed = body.get("changed")
        return 200, studio.quality(Path(body["root"]), changed), "application/json"
    if method == "POST" and path == "/api/quality/night":
        return 200, studio.quality_night(Path(body["root"]), body["night"]), "application/json"
    if method == "POST" and path == "/api/quality/baseline":
        return 200, studio.baseline(Path(body["root"]), body["mode"], body.get("accepted")), "application/json"
    if method == "POST" and path == "/api/quality/splits":
        return 200, {"files": studio.plan_splits(Path(body["root"]), body["now"])}, "application/json"
    if method == "POST" and path == "/api/deps":
        return 200, {"missing": studio.check_commit(body["diff"], Path(body["root"]), Path(body["lock"]), Path(body["env"]))}, "application/json"
    if method == "POST" and path == "/api/registry/check":
        return 200, studio.registry_check(Path(body["registry"]), Path(body["root"])), "application/json"
    if method == "POST" and path == "/api/host":
        from orchestrator.host_map import CookieJar
        jar = CookieJar()
        if body.get("sign_in"):
            jar.sign_in(body["sign_in"]["host"], body["sign_in"]["user"])
        return 200, studio.host_rewrite(body["host"], Path(body["registry"]), jar), "application/json"
    if method == "POST" and path == "/api/app-gate":
        return 200, {"problems": studio.app_problems(Path(body["root"]), body["plan"])}, "application/json"
    if method == "POST" and path == "/api/templates/sign":
        studio.sign_seat(body["seat"], body["now"])
        return 201, {"ok": True}, "application/json"
    if method == "POST" and path == "/api/policy":
        try:
            return 201, studio.policy(body["spec"], Path(body["dest"])), "application/json"
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
    return None
