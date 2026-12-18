"""One job: answer from a cited help article, or hand off."""


def answer(article: dict | None) -> dict:
    if not article or not article.get("id"):
        return {"ok": False, "handoff": True, "reason": "no source"}
    return {"ok": True, "answer": article["body"], "sources": [{"id": article["id"], "kind": "help"}]}
