"""The only orchestrator path that writes a memory row."""

from orchestrator.db.memory_io import insert_memory, rewrite_embedding, stale_embeddings

ALLOWED = {"proven", "unproven", "quarantined"}
PREFIX_DOCUMENT = "search_document: "


def document_text(text: str) -> str:
    return PREFIX_DOCUMENT + text


def put(conn, *, kind: str, title: str, body: str, trust: str = "unproven", uses: int = 0, workspace: str = "", role: str = "", task_kind: str = "", embedding: list[float] | None = None, embedding_model: str = "", created_at: str = "2026-12-18T00:00:00Z") -> str:
    if trust not in ALLOWED:
        raise ValueError("bad trust")
    return insert_memory(
        conn, kind, title, body, trust, uses, created_at,
        workspace=workspace, role=role, task_kind=task_kind,
        embedding=embedding, embedding_model=embedding_model,
    )


def reembed(conn, model: str, embed) -> int:
    changed = 0
    for row in stale_embeddings(conn, model):
        vector = list(embed(document_text(row["body"])))
        if not vector:
            raise ValueError("embedder returned nothing")
        rewrite_embedding(conn, row["id"], vector, model)
        changed += 1
    return changed
