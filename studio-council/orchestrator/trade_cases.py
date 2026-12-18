"""One job: compile one worked trade case into an acceptance test."""


def compile_case(case: dict) -> dict:
    for key in ("situation", "right_answer", "why"):
        if not case.get(key):
            raise ValueError("a case needs " + key)
    return {
        "name": case["situation"],
        "expect": case["right_answer"],
        "why": case["why"],
    }
