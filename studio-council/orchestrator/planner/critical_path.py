"""Longest dependency chain by P50."""


def critical_path(tasks: list[dict]) -> list[str]:
    by_id = {task["id"]: task for task in tasks}
    memo: dict[str, tuple[float, list[str]]] = {}

    def walk(tid: str) -> tuple[float, list[str]]:
        if tid in memo:
            return memo[tid]
        best_len = 0.0
        best_chain: list[str] = []
        for dep in by_id[tid]["deps"]:
            length, chain = walk(dep)
            if length > best_len:
                best_len, best_chain = length, chain
        memo[tid] = (best_len + by_id[tid]["p50"], best_chain + [tid])
        return memo[tid]

    winner: tuple[float, list[str]] = (0.0, [])
    for task in tasks:
        length, chain = walk(task["id"])
        if length > winner[0]:
            winner = (length, chain)
    return winner[1]
