"""Judgment fields for the B4.6 barn-supply worked example."""

OWNER_B46 = (
    "I want a barn supply tracker so people stop running out of feed. "
    "Low stock should text them. Make it look sharp."
)

ENGINEERING = {
    "role": "engineering",
    "goal": "Add a supplies module that records stock per barn and flags items below a reorder level.",
    "why": "Barn managers run out of feed because nobody sees stock falling.",
    "context": [
        "web/app/(app)/barn/",
        "web/components/barn/",
        "Reuse table horsegpt.inventory_items and membership from horsegpt.barn_members.",
    ],
    "constraints": (
        "No new login. No new table if inventory_items fits. "
        "Files stay at or under 300 lines, one component per file."
    ),
    "out_of_scope": "Sending SMS this milestone. Pricing. Visual restyle.",
    "output_format": "work_order.schema.json",
    "acceptance": [
        "A barn member adds an item and sees it listed.",
        "Stock below the reorder level creates one notification row, not two.",
        "A member of another barn gets zero rows from the supplies query.",
        "Lint, typecheck and the database tests exit 0.",
    ],
    "questions": [
        {
            "text": "Does inventory_items already carry a reorder level column?",
            "ask_whom": "council:architect",
            "default": "add reorder_level numeric",
        }
    ],
    "expert_frame": "A senior full-stack engineer checks data ownership and the security rule before any screen.",
}

GROWTH = {
    "role": "growth",
    "goal": "Position the supply tracker so barn managers try it in their first week.",
    "why": "The pain is running out of feed; the promise is knowing before the feed runs out.",
    "context": [
        "web/app/(app)/barn/",
        "Audience is barn managers already using the barn area. Proof is none yet.",
    ],
    "constraints": "One claim only. No income or health claims. Nothing that promises SMS before it ships.",
    "out_of_scope": "Pricing, feature scope, screen design.",
    "output_format": "growth_plan.schema.json",
    "acceptance": [
        "The promise can be checked against the engineering acceptance tests.",
        "Each channel test names a number and a date.",
        "No sentence a competitor could also say unchanged.",
    ],
    "questions": [
        {
            "text": "Is the first audience existing barn users or new sign-ups?",
            "ask_whom": "owner",
            "default": "existing barn users",
        }
    ],
    "expert_frame": "A growth lead asks who feels the pain most this week and what they must see to believe the promise.",
}


def judgments(role: str) -> dict:
    if role == "engineering":
        return dict(ENGINEERING)
    if role == "growth":
        return dict(GROWTH)
    raise KeyError(role)
