"""The 16 brief roles, the 14 templates, and the five race lines."""

ROLES = (
    "product",
    "design",
    "architect",
    "engineering",
    "qa-release",
    "ai-council",
    "growth",
    "money",
    "legal-safety",
    "ops-support",
    "office",
    "inspector",
    "ceo",
    "eng-exec",
    "qa-exec",
    "ops-exec",
)

TEMPLATE_FOR = {
    "eng-exec": "hands",
    "qa-exec": "hands",
    "ops-exec": "hands",
    "hands": "hands",
}

COUNCIL_TEMPLATES = (
    "product",
    "design",
    "architect",
    "engineering",
    "qa-release",
    "ai-council",
    "growth",
    "money",
    "legal-safety",
    "ops-support",
    "office",
    "inspector",
    "ceo",
)

TEMPLATE_ROLES = COUNCIL_TEMPLATES + ("hands",)

LEADS = {
    "product": "The user and the job to be done",
    "design": "Screens and states",
    "architect": "Fit with what exists",
    "engineering": "The exact change",
    "qa-release": "How it could be wrong",
    "ai-council": "Model behaviour",
    "growth": "The audience and the promise",
    "money": "Unit economics",
    "legal-safety": "Security, privacy, child safety",
    "ops-support": "Running it",
    "office": "Records",
    "inspector": "Evidence only",
    "ceo": "The date and the critical path",
    "hands": "Steps",
}

MUST = {
    "product": "Who uses it, top 3 user stories, what is out",
    "design": "Existing components to reuse (paths), tokens, empty/error/loading states",
    "architect": "Existing tables and modules to reuse, data ownership, security rules needed",
    "engineering": "File paths, function names, table names, test commands",
    "qa-release": "The diff, gate output, acceptance list",
    "ai-council": "Prompts touched, eval questions, cost per call",
    "growth": "Who it is for, the one claim, where they are, proof available",
    "money": "Price, cost drivers, plan it belongs to",
    "legal-safety": "What data, whose, minors involved",
    "ops-support": "Alerts, logs, backup, support answers",
    "office": "What to file where",
    "inspector": "Test output, screenshots, diff stats. No narrative from the builders",
    "ceo": "Tasks, estimates, risks",
    "hands": "Work order, worktree path, commands allowed",
}

OUTPUT = {
    "product": "PRD slice: stories, acceptance tests in plain words",
    "design": "Screen list with component map; no new component if one exists",
    "architect": "Module plan: files to add, tables, policies, reuse list",
    "engineering": "Work order",
    "qa-release": "pass or fail with the failing line and the reason",
    "ai-council": "Eval plan and pass bar",
    "growth": "Positioning, launch copy, 3 channel tests with a number to hit",
    "money": "Advisory note with numbers",
    "legal-safety": "Stop-right seats' verdicts",
    "ops-support": "Runbook slice",
    "office": "Filing done, list of rows",
    "inspector": "Verdict with the evidence line for each acceptance item",
    "ceo": "Plan",
    "hands": "Commits plus a result file",
}

RACE_LINES = (
    "The goal, the days left and today's limiting factor.",
    "Name who asked for each requirement you act on. If nobody can be named, question it before building it.",
    "Before you add, ask what can wait. Park it, never drop it, and say what you parked and where it is kept.",
    "If you are on the critical path and blocked for 30 minutes, switch to Plan B and say so. Off the critical path, waiting is fine and costs nothing.",
    "If the date can only be hit by skipping a step, say so plainly; the step stays and Andy brings Plan B or a scope cut.",
)

PERSPECTIVES = (
    "case: one builds the case",
    "breaker: one tries to break it",
    "receiver: one speaks for the person on the receiving end",
)

BREAKER_TARGETS = (
    "assumptions",
    "missing options",
    "knock-on effects",
    "the worst case",
)

BP3 = (
    "BP-3: when a retention number is red, items that move it rank above every flow item."
)


def template_name(role: str) -> str:
    if role not in ROLES and role not in TEMPLATE_ROLES:
        raise ValueError(role)
    return TEMPLATE_FOR.get(role, role)
