"""The B2 rules and the fourteen Standard upgrades. Each refusal is raised."""

ORDER = ("owner_rulebook", "standard_v1", "studio_prd")
CONTACT = {"deploy approval", "cannot build"}
BUSINESS = {"scope", "price", "audience", "date past p90"}
STOPS = ("Security", "Privacy", "Child safety", "Payments", "AI safety", "Release")
RULES = tuple(range(1, 15)) + (17, 18)
CANT = ("i can't", "i don't know", "not sure")
LADDER = ("fixer", "rerun", "repair", "plan_b", "andy", "owner")
SCOREBOARD = ("first_try", "objections_true", "andy_calls", "cycle_time", "escapes")


class RuleBreak(Exception):
    pass


def rank_sources(sources: list[str]) -> tuple[str, ...]:
    return tuple(sorted(sources, key=ORDER.index))


def owner_contact(kind: str, *, escalations_left: int, business: bool = False, default: str | None = None) -> str:
    if kind in CONTACT:
        if escalations_left > 0:
            raise RuleBreak("Andy is still working the escalation")
        return "owner"
    if business:
        if not default:
            raise RuleBreak("a business question carries a default")
        return "default"
    raise RuleBreak("the Owner is not asked")


def who_decides(change: str) -> str:
    if change in BUSINESS:
        return "business"
    return "andy"


def council_answer(models: list[str]) -> None:
    if len(set(models)) < 4:
        raise RuleBreak("a council answer uses four models")


def resolve_workspace(existing: dict[str, str], slug: str) -> str | None:
    return existing.get(slug)


def hands_write(path, worktree) -> None:
    resolved = path.resolve()
    root = worktree.resolve()
    if resolved != root and root not in resolved.parents:
        raise RuleBreak("hands write only inside the worktree")


def agent_action(action: str, *, approved: bool) -> None:
    if action in {"deploy", "prod_db"} and not approved:
        raise RuleBreak("agents never deploy or change the production database")


def key_text(text: str) -> None:
    folded = text.lower()
    if "api_key=" in folded or "password=" in folded or "secret=" in folded:
        raise RuleBreak("keys are never committed, prompted, or logged")


def accept_milestone(tests: list[bool], worker: str, reviewer: str, verdict: str) -> None:
    if len(tests) < 3 or not all(tests):
        raise RuleBreak("a milestone needs three passing acceptance tests")
    if reviewer == worker or verdict != "pass":
        raise RuleBreak("the review is a pass by someone other than the worker")


def mark_done(step: int) -> None:
    if step != 10:
        raise RuleBreak("an item is Done at step 10")


def mark_verified(bot: str) -> None:
    if bot != "inspector":
        raise RuleBreak("only the inspector writes Verified")


def stop_release(right: str) -> str:
    if right not in STOPS:
        raise RuleBreak("that is not one of the six stop rights")
    return "stop"


def legal_gate() -> None:
    raise RuleBreak("no legal gate")


def record_spend(amount: int) -> dict:
    return {"recorded": amount, "blocked": False}


def skip_test(action: str) -> None:
    if action in {"skip", "disable", "delete"}:
        raise RuleBreak("never skip, disable, or delete a test to get green")


def file_length(lines: int) -> None:
    if lines > 300:
        raise RuleBreak("one job stays within 300 lines")


def cut_for_date(kind: str) -> None:
    if kind == "step":
        raise RuleBreak("the planner cuts items, never steps")


def sessions(count: int, owners: list[bool]) -> None:
    if count > 3:
        raise RuleBreak("at most 3 work sessions at once")
    if owners.count(True) != 1:
        raise RuleBreak("one session owns the plan")


def ending(text: str) -> None:
    folded = text.lower()
    if any(phrase in folded for phrase in CANT):
        raise RuleBreak("no agent ends at I can't or I don't know")


def setup_ask(asked: set[str], ability: str) -> None:
    if ability in asked:
        raise RuleBreak("a second ask for the same ability is blocked")
    asked.add(ability)


def keep_complaint(heard: str, stored: str) -> None:
    if stored != heard:
        raise RuleBreak("a complaint is kept word for word")


def reply(pack: bool, cite: str | None, candidates: list[str]) -> str:
    if not pack:
        raise RuleBreak("no reply before the pack exists")
    if cite:
        return cite
    if not candidates:
        raise RuleBreak("an unresolvable reference is never guessed")
    return "Do you mean " + " or ".join(candidates) + "?"


def signatures(required: list[str], signed: dict[str, str]) -> None:
    missing = [name for name in required if name not in signed]
    if missing:
        raise RuleBreak("a missing signature blocks the merge")


def objection(check: str | None) -> None:
    if not check:
        raise RuleBreak("an objection hands over a check a machine can run")


def cannot_build(plan_a_failed: bool, plan_b_failed: bool) -> None:
    if not (plan_a_failed and plan_b_failed):
        raise RuleBreak("cannot build is only allowed after both plans failed")


def step_contract(step: dict) -> None:
    for field in ("enters", "leaves", "check"):
        if not step.get(field):
            raise RuleBreak("each step names what goes in, what comes out, and the check")


def ladder(events: list[str]) -> None:
    indexes = [LADDER.index(name) for name in events]
    if indexes != sorted(indexes):
        raise RuleBreak("the failure ladder stays in order")


def ready(tests_seen_failing: int, reuse: str, review: str, estimate: str) -> None:
    if tests_seen_failing < 3 or not reuse or not review or not estimate:
        raise RuleBreak("ready to build is a bar")


def lesson(playbook: list[str], failure: str) -> list[str]:
    return playbook + [failure]


def forecast(timings: int) -> str:
    if timings < 5:
        return "estimate"
    return "measured"


def question_card(questions: list[dict]) -> None:
    if len(questions) > 5:
        raise RuleBreak("one card holds at most five business questions")
    if any(not row.get("default") for row in questions):
        raise RuleBreak("each question is filled in with a default")


def export_bundle(files: list[str]) -> list[str]:
    if not files:
        raise RuleBreak("the export bundle lists the files the Owner owns")
    return list(files)


def scoreboard(numbers: dict) -> None:
    missing = [name for name in SCOREBOARD if name not in numbers]
    if missing:
        raise RuleBreak("the scoreboard has five numbers")
