"""Send a plan back with the first failing line."""


class PlanCheckError(ValueError):
    """The council gets the failing line."""


def _needs_cycle(edges: list[dict]) -> str:
    graph: dict[str, list[str]] = {}
    for edge in edges:
        if edge.get("kind") != "needs":
            continue
        graph.setdefault(edge["from"], []).append(edge["to"])
    seen = set()
    stack = set()

    def walk(node: str) -> str:
        if node in stack:
            return node
        if node in seen:
            return ""
        seen.add(node)
        stack.add(node)
        for nxt in graph.get(node, []):
            found = walk(nxt)
            if found:
                return found
        stack.remove(node)
        return ""

    for node in list(graph):
        found = walk(node)
        if found:
            return found
    return ""


def check_plan(plan: dict) -> dict:
    edges = plan.get("edges") or []
    cycle = _needs_cycle(edges)
    if cycle:
        raise PlanCheckError(f"cycle {cycle}")
    for node in plan.get("nodes") or []:
        name = node.get("id") or "node"
        if not node.get("owner"):
            raise PlanCheckError(f"unowned {name}")
        if node.get("level") == "task" and not node.get("done_check"):
            raise PlanCheckError(f"done_check {name}")
        if node.get("cross_department") and not node.get("other_owner"):
            raise PlanCheckError(f"edge owner {name}")
        if node.get("critical") and not node.get("scenarios"):
            raise PlanCheckError(f"scenario {name}")
        if node.get("slow") and not node.get("temporary_route"):
            raise PlanCheckError(f"slow {name}")
    if plan.get("finish_day", 0) > plan.get("capacity_day", 10**9):
        raise PlanCheckError("date past capacity")
    if plan.get("long_lead_index", 0) > 0:
        raise PlanCheckError("long-lead ordered late")
    return {"ok": True}


def rolling(milestones: list[dict], window: int = 14) -> list[dict]:
    kept = []
    for milestone in milestones:
        copy = dict(milestone)
        if copy.get("days_out", 0) > window:
            copy["tasks"] = []
        kept.append(copy)
    return kept
