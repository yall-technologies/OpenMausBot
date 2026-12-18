"""Hybrid recall: BM25, then cosine, fused by reciprocal rank."""

import math
import re

from orchestrator.db.memory_io import load_rows, rows_with_embeddings, unpack, word_hits

PREFIX_QUERY = "search_query: "


def _match(text: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", text)[:12]
    if not words:
        return '""'
    return " OR ".join(f'"{word}"' for word in words)


def _cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left)) or 1.0
    right_norm = math.sqrt(sum(b * b for b in right)) or 1.0
    return dot / (left_norm * right_norm)


def _keep(row, workspace: str, role: str = "", task_kind: str = "") -> bool:
    if row["trust"] == "quarantined" or row["superseded_by"]:
        return False
    if workspace and row["workspace"] not in ("", workspace):
        same_job = bool(role and task_kind and row["role"] == role and row["task_kind"] == task_kind)
        if not same_job:
            return False
    return True


def _fuse(word_ids: list[str], mean_ids: list[str], trust_of: dict[str, str]) -> list[str]:
    scores: dict[str, float] = {}
    for rank, row_id in enumerate(word_ids):
        weight = 1.0 if trust_of.get(row_id) == "proven" else 0.6
        scores[row_id] = scores.get(row_id, 0.0) + (weight / (50 + rank))
    for rank, row_id in enumerate(mean_ids):
        weight = 1.0 if trust_of.get(row_id) == "proven" else 0.6
        scores[row_id] = scores.get(row_id, 0.0) + (weight / (50 + rank))
    return sorted(scores, key=lambda row_id: scores[row_id], reverse=True)


def query_text(question: str) -> str:
    return PREFIX_QUERY + question


def recall(conn, question: str, *, workspace: str = "", role: str = "", task_kind: str = "", model: str = "nomic-embed-text", query_embedding: list[float] | None = None) -> list[dict]:
    word_ids = word_hits(conn, _match(query_text(question)), 60)
    word_rows = [row for row in load_rows(conn, word_ids) if _keep(row, workspace, role, task_kind)]
    mean_rows = []
    if query_embedding is not None:
        ranked = []
        for row in rows_with_embeddings(conn, model):
            if not _keep(row, workspace, role, task_kind):
                continue
            ranked.append((_cosine(query_embedding, unpack(row["embedding"], row["embedding_dim"])), row))
        ranked.sort(key=lambda item: item[0], reverse=True)
        mean_rows = [row for _score, row in ranked[:60]]
    trust_of = {row["id"]: row["trust"] for row in word_rows + mean_rows}
    ordered = _fuse([row["id"] for row in word_rows], [row["id"] for row in mean_rows], trust_of)
    by_id = {row["id"]: row for row in word_rows + mean_rows}
    chosen = []
    tokens = 0
    for row_id in ordered:
        row = by_id[row_id]
        cost = len(f"{row['title']} {row['body']}".split())
        if len(chosen) >= 5 or tokens + cost > 1500:
            break
        chosen.append({"id": row["id"], "title": row["title"], "body": row["body"], "trust": row["trust"]})
        tokens += cost
    return chosen
